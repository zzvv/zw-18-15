import request from './request.js'

export function listExpenses(params) {
  return request.get('/expenses', { params })
}

export function getExpense(id) {
  return request.get(`/expenses/${id}`)
}

export function createExpense(data) {
  return request.post('/expenses', data)
}

export function updateExpense(id, data) {
  return request.put(`/expenses/${id}`, data)
}

export function deleteExpense(id) {
  return request.delete(`/expenses/${id}`)
}

export function submitExpense(id) {
  return request.post(`/expenses/${id}/submit`)
}

export function approveExpense(id) {
  return request.post(`/expenses/${id}/approve`)
}

export function rejectExpense(id, data) {
  return request.post(`/expenses/${id}/reject`, data)
}

export function archiveExpense(id) {
  return request.post(`/expenses/${id}/archive`)
}
