// Record shapes returned by the API. Kept in step with backend/app/schemas.py.

export type Role = 'admin' | 'rep'

export interface Profile {
  id: string
  role: Role
  name: string
  email: string
  commission_pct: number
  is_active: boolean
  created_at: string
}

export interface Customer {
  id: string
  name: string
  email: string | null
  phone: string | null
  assigned_rep_id: string | null
  notes: string | null
  is_active: boolean
  created_at: string
}

export interface Product {
  id: string
  sku: string
  name: string
  cost_price: number
  wholesale_price: number // what reps sell to accounts at — a sale books at this
  retail_price: number // storefront / MSRP
  stock_qty: number
  low_stock_threshold: number
  is_active: boolean
  is_low_stock: boolean
  created_at: string
}

export interface Sale {
  id: string
  order_id: string
  product_id: string
  customer_id: string
  rep_id: string
  sale_date: string
  quantity: number
  unit_price: number
  commission_pct: number
  created_at: string
  line_total: number
  commission_amount: number
}

export interface SaleDetail extends Sale {
  product_name: string
  product_sku: string
  customer_name: string
  rep_name: string
}

export interface TokenResponse {
  access_token: string
  token_type: string
  user: Profile
}

export interface CommissionTier {
  from_box: number
  to_box: number | null
  rate_pct: number
}

/** One row as the admin edits it before saving; from_box is derived server-side. */
export interface CommissionTierInput {
  to_box: number | null
  rate_pct: number
}

export interface CommissionAdjustment {
  id: string
  rep_id: string
  rep_name: string
  amount: number // signed: + bonus, - deduction
  reason: string
  effective_date: string
  created_by: string
  created_at: string
}

export interface Period {
  date_from: string
  date_to: string
}

export interface DashboardTotals {
  revenue: number
  cost: number
  profit: number
  commission: number
  units: number
  orders: number
  sales_count: number
}

export interface RevenuePoint {
  date: string
  revenue: number
  units: number
  commission: number
}

export interface LeaderboardRow {
  rep_id: string
  rep_name: string
  revenue: number
  units: number
  commission: number
  orders: number
}

export interface DashboardResponse {
  period: Period
  totals: DashboardTotals
  revenue_series: RevenuePoint[]
  leaderboard: LeaderboardRow[]
}

export interface CommissionReportRow {
  rep_id: string
  rep_name: string
  units: number
  revenue: number
  base_commission: number // from the tier schedule
  adjustments: number // manual bonuses (+) / deductions (-)
  commission: number // base_commission + adjustments
  sales_count: number
  effective_pct: number
}

export interface CommissionReportResponse {
  period: Period
  rows: CommissionReportRow[]
  totals: CommissionReportRow
}
