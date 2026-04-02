import client from './client'
import type { DataResponse } from '@/types/common'
import type { DashboardData } from '@/types/dashboard'

export const dashboardApi = {
  get: () =>
    client
      .get<DataResponse<DashboardData>>('/dashboard')
      .then((r) => r.data.data),
}
