import client from './client'
import type { DataResponse } from '@/types/common'
import type { FeedbackRecord, FeedbackCreate } from '@/types/feedback'

export const feedbackApi = {
  create: (resultId: string, body: FeedbackCreate) =>
    client
      .post<DataResponse<FeedbackRecord>>(`/simulations/${resultId}/feedback`, body)
      .then((r) => r.data.data),

  list: (resultId: string) =>
    client
      .get<DataResponse<FeedbackRecord[]>>(`/simulations/${resultId}/feedback`)
      .then((r) => r.data.data),
}
