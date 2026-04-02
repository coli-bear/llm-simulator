import client from './client'
import type { DataResponse } from '@/types/common'
import type { SimulateResponse, SimulationResultSummary } from '@/types/simulation'

export const simulationsApi = {
  run: (scenarioId: string) =>
    client
      .post<DataResponse<SimulateResponse>>(`/scenarios/${scenarioId}/simulate`)
      .then((r) => r.data.data),

  listResults: (scenarioId: string) =>
    client
      .get<DataResponse<SimulationResultSummary[]>>(`/scenarios/${scenarioId}/results`)
      .then((r) => r.data.data),

  getResult: (resultId: string) =>
    client
      .get<DataResponse<SimulateResponse>>(`/results/${resultId}`)
      .then((r) => r.data.data),

  updateMemo: (resultId: string, memo: string | null) =>
    client
      .patch<DataResponse<SimulateResponse['simulation_result']>>(`/results/${resultId}/memo`, { memo })
      .then((r) => r.data.data),
}
