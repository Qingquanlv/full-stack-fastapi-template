const API_BASE = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "")

export type Role = string

export interface UserPublic {
  id: string
  email: string
  is_active: boolean
  full_name?: string | null
  roles: Role[]
  is_superuser: boolean
  can_manage_users: boolean
  created_at?: string | null
}

export interface UsersPublic {
  data: UserPublic[]
  count: number
}

export interface UserCreate {
  email: string
  password: string
  full_name?: string | null
  is_active?: boolean
  roles?: Role[] | null
  is_superuser?: boolean | null
}

export interface UserUpdate {
  email?: string | null
  password?: string | null
  full_name?: string | null
  is_active?: boolean | null
  roles?: Role[] | null
  is_superuser?: boolean | null
}

export interface UserUpdateMe {
  full_name?: string | null
  email?: string | null
}

export interface UpdatePassword {
  current_password: string
  new_password: string
}

export interface ItemPublic {
  id: string
  owner_id: string
  title: string
  description?: string | null
  created_at?: string | null
}

export interface ItemsPublic {
  data: ItemPublic[]
  count: number
}

export interface ItemCreate {
  title: string
  description?: string | null
}

export interface ItemUpdate {
  title?: string | null
  description?: string | null
}

export interface Message {
  message: string
}

export interface Token {
  access_token: string
  token_type: string
}

export interface LoginCredentials {
  username: string
  password: string
}

export class ApiError extends Error {
  status: number
  detail: unknown

  constructor(message: string, status: number, detail?: unknown) {
    super(message)
    this.name = "ApiError"
    this.status = status
    this.detail = detail
  }
}

function buildQuery(
  params?: Record<string, number | string | undefined>,
): string {
  if (!params) return ""
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined) {
      search.set(key, String(value))
    }
  }
  const query = search.toString()
  return query ? `?${query}` : ""
}

function extractDetailMessage(detail: unknown, fallback: string): string {
  if (typeof detail === "string" && detail.length > 0) {
    return detail
  }
  if (Array.isArray(detail) && detail.length > 0) {
    const first = detail[0] as { msg?: unknown }
    if (typeof first?.msg === "string") {
      return first.msg
    }
  }
  return fallback
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  const token = localStorage.getItem("access_token")
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`)
  }
  if (
    init.body !== undefined &&
    !(init.body instanceof FormData) &&
    !(init.body instanceof URLSearchParams) &&
    !headers.has("Content-Type")
  ) {
    headers.set("Content-Type", "application/json")
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
  })

  if (response.status === 401) {
    localStorage.removeItem("access_token")
    if (
      typeof window !== "undefined" &&
      !path.startsWith("/api/v1/login/") &&
      window.location.pathname !== "/login"
    ) {
      window.location.assign("/login")
    }
  }

  if (!response.ok) {
    let detail: unknown
    try {
      const data = (await response.json()) as { detail?: unknown }
      detail = data?.detail
    } catch {
      detail = undefined
    }
    const message = extractDetailMessage(
      detail,
      response.statusText || `Request failed with status ${response.status}`,
    )
    throw new ApiError(message, response.status, detail)
  }

  if (response.status === 204) {
    return undefined as T
  }

  return (await response.json()) as T
}

export const loginApi = {
  loginAccessToken(credentials: LoginCredentials): Promise<Token> {
    const body = new URLSearchParams({
      username: credentials.username,
      password: credentials.password,
    })
    return request<Token>("/api/v1/login/access-token", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body,
    })
  },
}

export const usersApi = {
  readUserMe(): Promise<UserPublic> {
    return request<UserPublic>("/api/v1/users/me")
  },

  updateUserMe(body: UserUpdateMe): Promise<UserPublic> {
    return request<UserPublic>("/api/v1/users/me", {
      method: "PATCH",
      body: JSON.stringify(body),
    })
  },

  updatePasswordMe(body: UpdatePassword): Promise<Message> {
    return request<Message>("/api/v1/users/me/password", {
      method: "PATCH",
      body: JSON.stringify(body),
    })
  },

  deleteUserMe(): Promise<Message> {
    return request<Message>("/api/v1/users/me", {
      method: "DELETE",
    })
  },

  readUsers(params?: { skip?: number; limit?: number }): Promise<UsersPublic> {
    return request<UsersPublic>(`/api/v1/users/${buildQuery(params)}`)
  },

  createUser(body: UserCreate): Promise<UserPublic> {
    return request<UserPublic>("/api/v1/users/", {
      method: "POST",
      body: JSON.stringify(body),
    })
  },

  updateUser(userId: string, body: UserUpdate): Promise<UserPublic> {
    return request<UserPublic>(`/api/v1/users/${userId}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    })
  },

  deleteUser(userId: string): Promise<Message> {
    return request<Message>(`/api/v1/users/${userId}`, {
      method: "DELETE",
    })
  },
}

export const rolesApi = {
  listRoles(): Promise<Role[]> {
    return request<Role[]>("/api/v1/users/roles")
  },
}

export const itemsApi = {
  readItems(params?: { skip?: number; limit?: number }): Promise<ItemsPublic> {
    return request<ItemsPublic>(`/api/v1/items/${buildQuery(params)}`)
  },

  readItem(id: string): Promise<ItemPublic> {
    return request<ItemPublic>(`/api/v1/items/${id}`)
  },

  createItem(body: ItemCreate): Promise<ItemPublic> {
    return request<ItemPublic>("/api/v1/items/", {
      method: "POST",
      body: JSON.stringify(body),
    })
  },

  updateItem(id: string, body: ItemUpdate): Promise<ItemPublic> {
    return request<ItemPublic>(`/api/v1/items/${id}`, {
      method: "PUT",
      body: JSON.stringify(body),
    })
  },

  deleteItem(id: string): Promise<Message> {
    return request<Message>(`/api/v1/items/${id}`, {
      method: "DELETE",
    })
  },
}
