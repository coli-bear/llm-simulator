import client from './client'
import type { PaginatedResponse, DataResponse } from '@/types/common'
import type { WorkloadProfile, ModelProfile, InfraProfile, PolicyProfile } from '@/types/profiles'

export const profilesApi = {
  listWorkloads: (page = 1, size = 100) =>
    client
      .get<PaginatedResponse<WorkloadProfile>>('/profiles/workloads', { params: { page, size } })
      .then((r) => r.data),

  listModels: (page = 1, size = 100) =>
    client
      .get<PaginatedResponse<ModelProfile>>('/profiles/models', { params: { page, size } })
      .then((r) => r.data),

  listInfra: (page = 1, size = 100) =>
    client
      .get<PaginatedResponse<InfraProfile>>('/profiles/infra', { params: { page, size } })
      .then((r) => r.data),

  listPolicies: (page = 1, size = 100) =>
    client
      .get<PaginatedResponse<PolicyProfile>>('/profiles/policies', { params: { page, size } })
      .then((r) => r.data),

  createWorkload: (body: Omit<WorkloadProfile, 'id' | 'created_at'>) =>
    client
      .post<DataResponse<WorkloadProfile>>('/profiles/workloads', body)
      .then((r) => r.data.data),

  createModel: (body: Omit<ModelProfile, 'id' | 'created_at'>) =>
    client
      .post<DataResponse<ModelProfile>>('/profiles/models', body)
      .then((r) => r.data.data),

  createInfra: (body: Omit<InfraProfile, 'id' | 'created_at'>) =>
    client
      .post<DataResponse<InfraProfile>>('/profiles/infra', body)
      .then((r) => r.data.data),

  createPolicy: (body: Omit<PolicyProfile, 'id' | 'created_at'>) =>
    client
      .post<DataResponse<PolicyProfile>>('/profiles/policies', body)
      .then((r) => r.data.data),

  updateWorkload: (id: string, body: Partial<Omit<WorkloadProfile, 'id' | 'created_at'>>) =>
    client.put<DataResponse<WorkloadProfile>>(`/profiles/workloads/${id}`, body).then((r) => r.data.data),

  updateModel: (id: string, body: Partial<Omit<ModelProfile, 'id' | 'created_at'>>) =>
    client.put<DataResponse<ModelProfile>>(`/profiles/models/${id}`, body).then((r) => r.data.data),

  updateInfra: (id: string, body: Partial<Omit<InfraProfile, 'id' | 'created_at'>>) =>
    client.put<DataResponse<InfraProfile>>(`/profiles/infra/${id}`, body).then((r) => r.data.data),

  updatePolicy: (id: string, body: Partial<Omit<PolicyProfile, 'id' | 'created_at'>>) =>
    client.put<DataResponse<PolicyProfile>>(`/profiles/policies/${id}`, body).then((r) => r.data.data),

  cloneWorkload: (id: string) =>
    client.post<DataResponse<WorkloadProfile>>(`/profiles/workloads/${id}/clone`).then((r) => r.data.data),
  cloneModel: (id: string) =>
    client.post<DataResponse<ModelProfile>>(`/profiles/models/${id}/clone`).then((r) => r.data.data),
  cloneInfra: (id: string) =>
    client.post<DataResponse<InfraProfile>>(`/profiles/infra/${id}/clone`).then((r) => r.data.data),
  clonePolicy: (id: string) =>
    client.post<DataResponse<PolicyProfile>>(`/profiles/policies/${id}/clone`).then((r) => r.data.data),
}
