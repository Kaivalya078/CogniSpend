/**
 * TypeScript types matching the CogniSpend backend Pydantic schemas.
 * These are the exact API contracts — do NOT modify without backend changes.
 */

// ─── Auth ────────────────────────────────────────────────────────
export interface RegisterRequest {
  email: string;
  password: string;
  display_name: string;
  currency?: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

// ─── User ────────────────────────────────────────────────────────
export interface UserResponse {
  id: string;
  email: string;
  display_name: string;
  currency: string;
  created_at: string;
  updated_at: string;
}

// ─── Financial Profile ──────────────────────────────────────────
export interface FinancialProfileCreate {
  monthly_income: string;
  fixed_expenses: string;
  emergency_fund_balance: string;
  monthly_savings_target: string;
  monthly_savings_actual: string;
  discretionary_spending_avg: string;
  effective_date?: string;
}

export interface FinancialProfileResponse {
  id: string;
  user_id: string;
  monthly_income: string;
  fixed_expenses: string;
  recurring_commitments_total: string;
  monthly_free_cash_flow: string;
  discretionary_spending_avg: string;
  emergency_fund_balance: string;
  emergency_buffer_months: string;
  monthly_savings_target: string;
  monthly_savings_actual: string;
  monthly_savings_rate: string;
  cashflow_variance: string | null;
  is_current: boolean;
  effective_date: string;
  created_at: string;
}

// ─── Purchase Item ───────────────────────────────────────────────
export interface PurchaseItemResponse {
  id: string;
  user_id: string;
  name: string;
  category: string;
  target_price: string;
  current_best_price: string | null;
  url: string | null;
  user_priority: number;
  urgency: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

// ─── Recommendation ─────────────────────────────────────────────
export interface RecommendationResponse {
  id: string;
  user_id: string;
  purchase_item_id: string;
  financial_profile_id: string;
  score: number;
  verdict: string;
  scoring_model_version: string;
  factor_scores: Record<string, number>;
  summary: string;
  factor_explanations: Record<string, string>;
  warnings: string[];
  suggestions: string[];
  created_at: string;
}

export type Verdict = 'buy_now' | 'reasonable' | 'wait' | 'save_longer' | 'avoid';

// ─── Alert ───────────────────────────────────────────────────────
export interface AlertResponse {
  id: string;
  user_id: string;
  alert_type: string;
  severity: string;
  title: string;
  message: string;
  is_read: boolean;
  purchase_item_id: string | null;
  recommendation_id: string | null;
  created_at: string;
}

// ─── Decision Flow ───────────────────────────────────────────────
export interface DecisionRequest {
  name: string;
  category: string;
  price: string;
  url?: string;
  user_priority?: number;
  urgency?: string;
}

export interface DecisionResponse {
  purchase_item: PurchaseItemResponse;
  recommendation: RecommendationResponse;
  alerts: AlertResponse[];
}

// ─── Sandbox ─────────────────────────────────────────────────────
export interface SandboxRequest {
  monthly_income: number;
  fixed_expenses: number;
  recurring_commitments_total: number;
  emergency_fund_balance: number;
  monthly_savings_target: number;
  monthly_savings_actual: number;
  discretionary_spending_avg: number;
  item_price: number;
  user_priority: number;
  urgency: string;
  price_trend_direction?: string;
  has_competing_goals?: boolean;
}

export interface SandboxResponse {
  score: number;
  verdict: string;
  factor_scores: Record<string, number>;
  factor_explanations: Record<string, string>;
  warnings: string[];
  suggestions: string[];
  weights_used: Record<string, number>;
}

// ─── Recurring Commitment ────────────────────────────────────────
export interface RecurringCommitmentResponse {
  id: string;
  user_id: string;
  name: string;
  amount: string;
  frequency: string;
  monthly_equivalent: string;
  category: string;
  is_active: boolean;
  start_date: string;
  end_date: string | null;
  created_at: string;
  updated_at: string;
}

// ─── Savings Goal ────────────────────────────────────────────────
export interface SavingsGoalResponse {
  id: string;
  user_id: string;
  name: string;
  target_amount: string;
  current_amount: string;
  target_date: string | null;
  priority: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}
