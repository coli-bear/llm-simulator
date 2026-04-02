import client from './client'
import type { PaginatedResponse, DataResponse } from '@/types/common'
import type { BenchmarkRecord, BenchmarkCreate } from '@/types/benchmark'

export const benchmarksApi = {
  list: (params?: { gpu_type?: string; model_family?: string; page?: number; size?: number }) =>
    client
      .get<PaginatedResponse<BenchmarkRecord>>('/benchmarks', { params })
      .then((r) => r.data),

  create: (body: BenchmarkCreate) =>
    client
      .post<DataResponse<BenchmarkRecord>>('/benchmarks', body)
      .then((r) => r.data.data),

  delete: (id: string) => client.delete(`/benchmarks/${id}`),
}
