export interface DataResponse<T> {
  data: T
}

export interface PaginatedResponse<T> {
  data: T[]
  meta: {
    total: number
    page: number
    size: number
  }
}

export interface ApiError {
  error: {
    code: string
    message: string
    detail?: unknown
  }
}
