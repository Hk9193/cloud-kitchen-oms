import { apiClient } from './apiClient'
import type {
  BestSellingItem,
  CategoryWithItems,
  CreateExpenseInput,
  CreateOrderInput,
  DailyRevenuePoint,
  Expense,
  InventoryItem,
  Order,
  OrderStatus,
  PaginatedOrders,
  PeriodSummary,
  PlatformBreakdownRow,
  RestaurantStatus,
  TodayOverview,
  TokenResponse,
  User,
} from '../types'

// WHY OAuth2PasswordRequestForm-compatible body (URLSearchParams, not JSON):
// the backend's /api/auth/login endpoint uses FastAPI's OAuth2PasswordRequestForm
// (see backend app/api/v1/auth.py), which only accepts
// application/x-www-form-urlencoded — this keeps the Swagger "Authorize"
// button and this frontend call hitting the exact same contract.
export async function login(email: string, password: string): Promise<TokenResponse> {
  const body = new URLSearchParams()
  body.set('username', email)
  body.set('password', password)
  const { data } = await apiClient.post<TokenResponse>('/api/auth/login', body, {
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
  })
  return data
}

export async function fetchCurrentUser(): Promise<User> {
  const { data } = await apiClient.get<User>('/api/auth/me')
  return data
}

export async function fetchTodayOverview(): Promise<TodayOverview> {
  const { data } = await apiClient.get<TodayOverview>('/api/analytics/dashboard/today')
  return data
}

// --- Restaurant status (open / closed for orders) ---

export async function fetchRestaurantStatus(): Promise<RestaurantStatus> {
  const { data } = await apiClient.get<RestaurantStatus>('/api/restaurant/status')
  return data
}

export async function updateRestaurantStatus(isAcceptingOrders: boolean): Promise<RestaurantStatus> {
  const { data } = await apiClient.patch<RestaurantStatus>('/api/restaurant/status', {
    is_accepting_orders: isAcceptingOrders,
  })
  return data
}

// --- Phase 2: Menu ---

export async function fetchMenu(): Promise<CategoryWithItems[]> {
  const { data } = await apiClient.get<CategoryWithItems[]>('/api/menu')
  return data
}

export async function toggleMenuItemStock(itemId: string): Promise<void> {
  await apiClient.patch(`/api/menu/${itemId}/toggle-stock`)
}

// --- Phase 2: Orders ---

export async function fetchOrders(status?: OrderStatus, page = 1): Promise<PaginatedOrders> {
  const { data } = await apiClient.get<PaginatedOrders>('/api/orders', {
    params: { status, page, page_size: 20 },
  })
  return data
}

export async function createOrder(payload: CreateOrderInput): Promise<Order> {
  const { data } = await apiClient.post<Order>('/api/orders', payload)
  return data
}

export async function updateOrderStatus(orderId: string, status: OrderStatus): Promise<Order> {
  const { data } = await apiClient.patch<Order>(`/api/orders/${orderId}/status`, { status })
  return data
}

// --- Phase 4: Inventory ---

export async function fetchInventory(): Promise<InventoryItem[]> {
  const { data } = await apiClient.get<InventoryItem[]>('/api/inventory')
  return data
}

export async function adjustStock(itemId: string, quantityChange: number, note?: string): Promise<InventoryItem> {
  const { data } = await apiClient.post<InventoryItem>(`/api/inventory/${itemId}/adjust`, {
    quantity_change: quantityChange,
    note,
  })
  return data
}

export async function createInventoryItem(payload: {
  name: string
  unit: string
  current_stock: number
  minimum_stock: number
}): Promise<InventoryItem> {
  const { data } = await apiClient.post<InventoryItem>('/api/inventory', payload)
  return data
}

// --- Phase 5: Analytics + Expenses ---

export async function fetchPlatformBreakdown(): Promise<PlatformBreakdownRow[]> {
  const { data } = await apiClient.get<PlatformBreakdownRow[]>('/api/analytics/platforms')
  return data
}

export async function fetchPeriodSummary(): Promise<PeriodSummary> {
  const { data } = await apiClient.get<PeriodSummary>('/api/analytics/summary')
  return data
}

export async function fetchRevenueTrend(): Promise<DailyRevenuePoint[]> {
  const { data } = await apiClient.get<DailyRevenuePoint[]>('/api/analytics/revenue-trend')
  return data
}

export async function fetchBestSellers(): Promise<BestSellingItem[]> {
  const { data } = await apiClient.get<BestSellingItem[]>('/api/analytics/best-sellers')
  return data
}

export async function fetchExpenses(): Promise<Expense[]> {
  const { data } = await apiClient.get<Expense[]>('/api/expenses')
  return data
}

export async function createExpense(payload: CreateExpenseInput): Promise<Expense> {
  const { data } = await apiClient.post<Expense>('/api/expenses', payload)
  return data
}

// --- Phase 6: Platform simulation ---

export async function fetchSimulatablePlatforms(): Promise<string[]> {
  const { data } = await apiClient.get<string[]>('/api/platforms/simulatable')
  return data
}

export async function simulateOrder(platform: string): Promise<Order> {
  const { data } = await apiClient.post<Order>(`/api/platforms/simulate/${platform}`)
  return data
}
