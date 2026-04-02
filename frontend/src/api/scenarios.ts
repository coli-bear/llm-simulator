import client from './client'
import type { PaginatedResponse, DataResponse } from '@/types/common'
import type { Scenario, ScenarioDetail, ScenarioCreate, ScenarioUpdate, ScenarioVersion } from '@/types/scenario'

export const scenariosApi = {
  list: (params?: { name?: string; status?: string; objective?: string; page?: number; size?: number }) =>
    client
      .get<PaginatedResponse<Scenario>>('/scenarios', { params: { page: 1, size: 50, ...params } })
      .then((r) => r.data),

  get: (id: string) =>
    client
      .get<DataResponse<ScenarioDetail>>(`/scenarios/${id}`)
      .then((r) => r.data.data),

  create: (body: ScenarioCreate) =>
    client
      .post<DataResponse<Scenario>>('/scenarios', body)
      .then((r) => r.data.data),

  update: (id: string, body: ScenarioUpdate) =>
    client
      .put<DataResponse<Scenario>>(`/scenarios/${id}`, body)
      .then((r) => r.data.data),

  listVersions: (id: string) =>
    client
      .get<DataResponse<ScenarioVersion[]>>(`/scenarios/${id}/versions`)
      .then((r) => r.data.data),

  clone: (id: string) =>
    client
      .post<DataResponse<Scenario>>(`/scenarios/${id}/clone`)
      .then((r) => r.data.data),

  delete: (id: string) => client.delete(`/scenarios/${id}`),
}
