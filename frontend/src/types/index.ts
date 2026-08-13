// WHY these types mirror app/schemas/auth.py and app/api/v1/dashboard.py
// field-for-field: keeping frontend and backend contracts in sync by hand is
// fragile, but for Phase 1 (before a codegen step like openapi-typescript is
// wired in) this is the simplest way to get type safety on API responses.
// TODO(later phase): generate this file from FastAPI's OpenAPI schema instead
// of hand-maintaining it, once the API surface stabilizes past Phase 1.

export type UserRole = 'OWNER' | 'MANAGER' | 'KITCHEN_STAFF' | 'CASHIER'

export interface User {
  id: string
  restaurant_id: string
  full_name: string
  email: string
  role: UserRole
  is_active: boolean
}

export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
  user: User
}

// --- Restaurant status (open / closed for orders) ---

export interface RestaurantStatus {
  is_accepting_orders: boolean
}

export interface TodayOverview {
  total_orders: number
  new_orders: number
  preparing: number
  ready: number
  completed: number
  cancelled: number
  todays_revenue: number
  average_order_value: number
}

// --- Phase 2: Menu ---

export interface MenuItem {
  id: string
  category_id: string
  name: string
  description: string | null
  image_url: string | null
  price: string
  gst_percentage: string
  preparation_time_minutes: number
  is_active: boolean
  is_out_of_stock: boolean
}

export interface Category {
  id: string
  name: string
  sort_order: number
  is_active: boolean
}

export interface CategoryWithItems extends Category {
  menu_items: MenuItem[]
}

// --- Phase 2: Orders ---

export type OrderPlatform = 'ZOMATO' | 'SWIGGY' | 'MAGICPIN' | 'TWING' | 'ONDC' | 'DIRECT' | 'MANUAL'

export type OrderStatus =
  | 'NEW'
  | 'ACCEPTED'
  | 'PREPARING'
  | 'READY'
  | 'OUT_FOR_DELIVERY'
  | 'COMPLETED'
  | 'CANCELLED'
  | 'REJECTED'

export type PaymentStatus = 'PENDING' | 'PAID' | 'FAILED' | 'REFUNDED'

export interface OrderItem {
  id: string
  menu_item_id: string | null
  item_name: string
  quantity: number
  unit_price: string
  special_instructions: string | null
}

export interface Order {
  id: string
  order_number: string
  platform: OrderPlatform
  status: OrderStatus
  payment_status: PaymentStatus
  customer_name: string | null
  customer_phone: string | null
  special_instructions: string | null
  subtotal: string
  tax_amount: string
  platform_commission: string
  total_amount: string
  created_at: string
  items: OrderItem[]
}

export interface PaginatedOrders {
  items: Order[]
  total: number
  page: number
  page_size: number
}

export interface CreateOrderItemInput {
  menu_item_id?: string
  item_name: string
  quantity: number
  unit_price: number
  special_instructions?: string
}

export interface CreateOrderInput {
  platform: OrderPlatform
  customer_name?: string
  customer_phone?: string
  special_instructions?: string
  items: CreateOrderItemInput[]
}

// --- Phase 4: Inventory ---

export type StockUnit = 'KG' | 'G' | 'L' | 'ML' | 'PIECE' | 'PACK'

export interface InventoryItem {
  id: string
  name: string
  unit: StockUnit
  current_stock: string
  minimum_stock: string
  purchase_price: string | null
  supplier: string | null
  is_low_stock: boolean
}

// --- Phase 5: Analytics + Expenses ---

export interface PlatformBreakdownRow {
  platform: string
  orders: number
  revenue: string
  average_order_value: string
}

export interface PeriodSummary {
  period_start: string
  period_end: string
  orders: number
  revenue: string
  cancelled_orders: number
  average_order_value: string
  total_expenses: string
  estimated_profit: string
}

export interface DailyRevenuePoint {
  date: string
  revenue: string
  orders: number
}

export interface BestSellingItem {
  item_name: string
  quantity_sold: number
  revenue: string
}

export interface Expense {
  id: string
  category: string
  description: string | null
  amount: string
  expense_date: string
}

export interface CreateExpenseInput {
  category: string
  description?: string
  amount: number
  expense_date: string
}
