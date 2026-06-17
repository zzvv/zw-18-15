from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from app.core.database import get_db
from app.models.models import Expense, ExpenseStatus, UserRole
from app.schemas.schemas import ExpenseOut, ExpenseCreate, ExpenseUpdate, ExpenseReject
from app.routers.auth import get_current_user

router = APIRouter()


def is_admin(current_user):
    return current_user.role == UserRole.ADMIN


def is_finance(current_user):
    return current_user.role == UserRole.FINANCE


def is_reviewer(current_user):
    return is_admin(current_user) or is_finance(current_user)


def is_submitter(expense, current_user):
    return expense.submitter_id == current_user.id


def can_view_all(current_user):
    return is_reviewer(current_user)


def can_edit_expense(expense, current_user):
    if is_admin(current_user):
        return True
    if is_submitter(expense, current_user) and expense.status in [ExpenseStatus.DRAFT, ExpenseStatus.REJECTED]:
        return True
    return False


def can_delete_expense(expense, current_user):
    if is_admin(current_user):
        return True
    if is_submitter(expense, current_user) and expense.status == ExpenseStatus.DRAFT:
        return True
    return False


def can_submit_expense(expense, current_user):
    return is_submitter(expense, current_user) and expense.status in [ExpenseStatus.DRAFT, ExpenseStatus.REJECTED]


def can_approve_expense(expense, current_user):
    return is_reviewer(current_user) and expense.status == ExpenseStatus.SUBMITTED


def can_reject_expense(expense, current_user):
    return is_reviewer(current_user) and expense.status == ExpenseStatus.SUBMITTED


def can_archive_expense(expense, current_user):
    return is_reviewer(current_user) and expense.status == ExpenseStatus.APPROVED


@router.get("", response_model=List[ExpenseOut])
def list_expenses(
    vehicle_id: Optional[int] = None,
    expense_type: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    q = db.query(Expense).order_by(Expense.created_at.desc())
    if not can_view_all(current_user):
        q = q.filter(Expense.submitter_id == current_user.id)
    if vehicle_id:
        q = q.filter(Expense.vehicle_id == vehicle_id)
    if expense_type:
        q = q.filter(Expense.expense_type == expense_type)
    if status:
        q = q.filter(Expense.status == status)
    return q.all()


@router.get("/{expense_id}", response_model=ExpenseOut)
def get_expense(expense_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    e = db.query(Expense).filter(Expense.id == expense_id).first()
    if not e:
        raise HTTPException(status_code=404, detail="费用记录不存在")
    if not can_view_all(current_user) and not is_submitter(e, current_user):
        raise HTTPException(status_code=403, detail="无权查看")
    return e


@router.post("", response_model=ExpenseOut)
def create_expense(data: ExpenseCreate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    if is_reviewer(current_user):
        raise HTTPException(status_code=403, detail="财务审核人和管理员无需录入费用，仅提交人可新增")
    e = Expense(**data.dict(), status=ExpenseStatus.DRAFT, submitter_id=current_user.id)
    db.add(e)
    db.commit()
    db.refresh(e)
    return e


@router.put("/{expense_id}", response_model=ExpenseOut)
def update_expense(expense_id: int, data: ExpenseUpdate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    e = db.query(Expense).filter(Expense.id == expense_id).first()
    if not e:
        raise HTTPException(status_code=404, detail="费用记录不存在")
    if not can_edit_expense(e, current_user):
        raise HTTPException(status_code=403, detail="无权编辑")
    update_data = data.dict(exclude_unset=True)
    for k, v in update_data.items():
        setattr(e, k, v)
    db.commit()
    db.refresh(e)
    return e


@router.delete("/{expense_id}")
def delete_expense(expense_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    e = db.query(Expense).filter(Expense.id == expense_id).first()
    if not e:
        raise HTTPException(status_code=404, detail="费用记录不存在")
    if not is_admin(current_user) and e.status != ExpenseStatus.DRAFT:
        raise HTTPException(status_code=400, detail="仅草稿状态可删除")
    if not can_delete_expense(e, current_user):
        raise HTTPException(status_code=403, detail="无权删除")
    db.delete(e)
    db.commit()
    return {"message": "删除成功"}


@router.post("/{expense_id}/submit", response_model=ExpenseOut)
def submit_expense(expense_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    e = db.query(Expense).filter(Expense.id == expense_id).first()
    if not e:
        raise HTTPException(status_code=404, detail="费用记录不存在")
    if not can_submit_expense(e, current_user):
        raise HTTPException(status_code=403, detail="无权提交")
    if e.status not in [ExpenseStatus.DRAFT, ExpenseStatus.REJECTED]:
        raise HTTPException(status_code=400, detail="当前状态不可提交")
    e.status = ExpenseStatus.SUBMITTED
    e.submitted_at = datetime.now()
    e.reject_reason = None
    db.commit()
    db.refresh(e)
    return e


@router.post("/{expense_id}/approve", response_model=ExpenseOut)
def approve_expense(expense_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    if not is_reviewer(current_user):
        raise HTTPException(status_code=403, detail="无权审核")
    e = db.query(Expense).filter(Expense.id == expense_id).first()
    if not e:
        raise HTTPException(status_code=404, detail="费用记录不存在")
    if e.status != ExpenseStatus.SUBMITTED:
        raise HTTPException(status_code=400, detail="仅已提交状态可审核")
    e.status = ExpenseStatus.APPROVED
    e.reviewer_id = current_user.id
    e.reviewed_at = datetime.now()
    db.commit()
    db.refresh(e)
    return e


@router.post("/{expense_id}/reject", response_model=ExpenseOut)
def reject_expense(expense_id: int, data: ExpenseReject, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    if not is_reviewer(current_user):
        raise HTTPException(status_code=403, detail="无权驳回")
    e = db.query(Expense).filter(Expense.id == expense_id).first()
    if not e:
        raise HTTPException(status_code=404, detail="费用记录不存在")
    if e.status != ExpenseStatus.SUBMITTED:
        raise HTTPException(status_code=400, detail="仅已提交状态可驳回")
    e.status = ExpenseStatus.REJECTED
    e.reviewer_id = current_user.id
    e.reviewed_at = datetime.now()
    e.reject_reason = data.reject_reason
    db.commit()
    db.refresh(e)
    return e


@router.post("/{expense_id}/archive", response_model=ExpenseOut)
def archive_expense(expense_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    if not is_reviewer(current_user):
        raise HTTPException(status_code=403, detail="无权归档")
    e = db.query(Expense).filter(Expense.id == expense_id).first()
    if not e:
        raise HTTPException(status_code=404, detail="费用记录不存在")
    if e.status != ExpenseStatus.APPROVED:
        raise HTTPException(status_code=400, detail="仅已审核状态可归档")
    e.status = ExpenseStatus.ARCHIVED
    e.archived_at = datetime.now()
    db.commit()
    db.refresh(e)
    return e
