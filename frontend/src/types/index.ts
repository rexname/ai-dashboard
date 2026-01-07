/**
 * TypeScript type definitions for the AI Trading Journal Dashboard
 *
 * This file contains all shared types used across the frontend application.
 */

// ============================================================================
// Enums
// ============================================================================

export enum TradeStatus {
  OPEN = 'OPEN',
  CLOSED = 'CLOSED',
}

export enum MarketType {
  CRYPTO = 'CRYPTO',
  FOREX = 'FOREX',
  STOCK = 'STOCK',
  COMMODITY = 'COMMODITY',
}

export enum TradeDirection {
  LONG = 'LONG',
  SHORT = 'SHORT',
}

export enum TradeResult {
  WIN = 'WIN',
  LOSS = 'LOSS',
  BREAKEVEN = 'BREAKEVEN',
}

export enum ReportType {
  WEEKLY = 'weekly',
  MONTHLY = 'monthly',
  CUSTOM = 'custom',
}

// ============================================================================
// User Types
// ============================================================================

export interface User {
  id: number;
  email: string;
  username: string;
  full_name: string | null;
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
  updated_at: string;
  last_login: string | null;
}

export interface UserInfo {
  id: number;
  email: string;
  username: string;
  full_name: string | null;
}

// ============================================================================
// Authentication Types
// ============================================================================

export interface LoginRequest {
  email: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: UserInfo;
}

export interface RegisterRequest {
  email: string;
  username: string;
  password: string;
  full_name?: string;
}

export interface RegisterResponse {
  id: number;
  email: string;
  username: string;
  full_name: string | null;
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
  message: string;
}

export interface RefreshTokenRequest {
  refresh_token: string;
}

export interface RefreshTokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface ChangePasswordRequest {
  current_password: string;
  new_password: string;
}

// ============================================================================
// Trade Types
// ============================================================================

export interface Trade {
  id: number;
  user_id: number;
  date_open: string;
  date_close: string | null;
  status: TradeStatus;
  symbol: string;
  market: MarketType;
  direction: TradeDirection;
  entry_price: string;
  exit_price: string | null;
  size: string;
  leverage: string | null;
  pnl: string | null;
  pnl_percent: string | null;
  fees: string;
  strategy_tag: string | null;
  setup_type: string | null;
  timeframe: string | null;
  notes: string | null;
  screenshot_url: string | null;
  ai_insight: string | null;
  emotion_tag: string | null;
  risk_reward_ratio: string | null;
  stop_loss: string | null;
  take_profit: string | null;
  created_at: string;
  updated_at: string;
}

export interface TradeCreate {
  symbol: string;
  market: MarketType;
  direction: TradeDirection;
  entry_price: string;
  size: string;
  date_open?: string;
  leverage?: string;
  fees?: string;
  strategy_tag?: string;
  setup_type?: string;
  timeframe?: string;
  notes?: string;
  screenshot_url?: string;
  emotion_tag?: string;
  risk_reward_ratio?: string;
  stop_loss?: string;
  take_profit?: string;
}

export interface TradeUpdate {
  symbol?: string;
  market?: MarketType;
  direction?: TradeDirection;
  entry_price?: string;
  exit_price?: string;
  size?: string;
  leverage?: string;
  fees?: string;
  strategy_tag?: string;
  setup_type?: string;
  timeframe?: string;
  notes?: string;
  screenshot_url?: string;
  emotion_tag?: string;
  risk_reward_ratio?: string;
  stop_loss?: string;
  take_profit?: string;
  date_open?: string;
  date_close?: string;
  status?: TradeStatus;
}

export interface TradeQuickUpdate {
  stop_loss?: string;
  take_profit?: string;
  notes?: string;
}

export interface TradeClose {
  exit_price: string;
  date_close?: string;
  fees?: string;
  notes?: string;
}

export interface TradeFilters {
  status?: TradeStatus;
  symbol?: string;
  market?: MarketType;
  direction?: TradeDirection;
  strategy_tag?: string;
  date_from?: string;
  date_to?: string;
  result?: TradeResult;
}

export interface TradeListResponse {
  trades: Trade[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

// ============================================================================
// Analytics Types
// ============================================================================

export interface AnalyticsSummary {
  total_trades: number;
  open_trades: number;
  closed_trades: number;
  winning_trades: number;
  losing_trades: number;
  breakeven_trades: number;
  win_rate: string;
  loss_rate: string;
  total_pnl: string;
  average_pnl: string;
  average_pnl_percent: string;
  average_win: string;
  average_loss: string;
  largest_win: string;
  largest_loss: string;
  profit_factor: string | null;
  average_rr: string | null;
  max_drawdown: string;
  max_drawdown_percent: string;
  current_streak: number;
  max_win_streak: number;
  max_loss_streak: number;
  average_trade_duration_hours: string | null;
  trades_this_week: number;
  trades_this_month: number;
  pnl_this_week: string;
  pnl_this_month: string;
  period_start: string | null;
  period_end: string | null;
}

export interface WinRateDataPoint {
  date: string;
  win_rate: string;
  total_trades: number;
  winning_trades: number;
}

export interface PnLDataPoint {
  date: string;
  pnl: string;
  cumulative_pnl: string;
  trade_count: number;
}

export interface SymbolDistribution {
  symbol: string;
  count: number;
  percentage: string;
  total_pnl: string;
  win_rate: string;
}

// ============================================================================
// Calendar Types
// ============================================================================

export interface CalendarTrade {
  id: number;
  symbol: string;
  direction: string;
  status: string;
  pnl: string | null;
  pnl_percent: string | null;
  result: TradeResult | null;
}

export interface CalendarDay {
  date: string;
  trades: CalendarTrade[];
  trade_count: number;
  winning_trades: number;
  losing_trades: number;
  total_pnl: string;
  day_result: 'PROFIT' | 'LOSS' | 'BREAKEVEN' | null;
}

export interface CalendarResponse {
  year: number;
  month: number;
  days: CalendarDay[];
  monthly_pnl: string;
  monthly_trades: number;
  monthly_win_rate: string;
  profitable_days: number;
  losing_days: number;
}

// ============================================================================
// AI Types
// ============================================================================

export interface AIInsightRequest {
  include_market_context?: boolean;
  include_psychology?: boolean;
  include_improvement?: boolean;
}

export interface AIInsightResponse {
  trade_id: number;
  insight: string;
  key_observations: string[];
  strengths: string[];
  weaknesses: string[];
  suggestions: string[];
  sentiment: 'positive' | 'negative' | 'neutral' | null;
  confidence_score: number | null;
  generated_at: string;
  is_mock: boolean;
}

export interface AIReportRequest {
  report_type: ReportType;
  date_from?: string;
  date_to?: string;
  include_patterns?: boolean;
  include_psychology?: boolean;
  include_recommendations?: boolean;
}

export interface TradingPattern {
  pattern_name: string;
  description: string;
  frequency: number;
  impact: 'positive' | 'negative' | 'neutral';
  examples: number[];
}

export interface PsychologyInsight {
  category: string;
  observation: string;
  severity: 'low' | 'medium' | 'high';
  recommendation: string | null;
}

export interface PerformanceMetrics {
  total_trades: number;
  winning_trades: number;
  losing_trades: number;
  win_rate: string;
  total_pnl: string;
  average_pnl: string;
  best_trade_pnl: string;
  worst_trade_pnl: string;
  average_winner: string;
  average_loser: string;
  profit_factor: string | null;
  max_consecutive_wins: number;
  max_consecutive_losses: number;
  most_traded_symbol: string | null;
  best_performing_symbol: string | null;
  worst_performing_symbol: string | null;
  best_strategy: string | null;
  worst_strategy: string | null;
}

export interface AIReportResponse {
  report_type: ReportType;
  date_from: string;
  date_to: string;
  generated_at: string;
  executive_summary: string;
  performance_metrics: PerformanceMetrics;
  patterns_identified: TradingPattern[];
  psychology_insights: PsychologyInsight[];
  key_strengths: string[];
  areas_for_improvement: string[];
  recommendations: string[];
  suggested_goals: string[];
  trades_analyzed: number;
  is_mock: boolean;
}

export interface AIHealthResponse {
  service_enabled: boolean;
  api_key_configured: boolean;
  model: string;
  status: 'healthy' | 'degraded' | 'unavailable';
  last_request_at: string | null;
  error_message: string | null;
}

// ============================================================================
// API Types
// ============================================================================

export interface ApiError {
  error: {
    code: string;
    message: string;
    details?: Record<string, unknown>;
  };
}

export interface PaginationParams {
  page?: number;
  page_size?: number;
}

export interface DateRangeParams {
  date_from?: string;
  date_to?: string;
}

// ============================================================================
// UI Types
// ============================================================================

export interface SelectOption {
  value: string;
  label: string;
}

export interface TabItem {
  id: string;
  label: string;
  icon?: React.ComponentType<{ className?: string }>;
}

export interface BreadcrumbItem {
  label: string;
  href?: string;
}

export interface ToastProps {
  title: string;
  description?: string;
  variant?: 'default' | 'destructive' | 'success';
}

// ============================================================================
// Form Types
// ============================================================================

export interface FormFieldError {
  field: string;
  message: string;
}

export interface ValidationResult {
  valid: boolean;
  errors: FormFieldError[];
}

// ============================================================================
// Chart Types
// ============================================================================

export interface ChartDataPoint {
  name: string;
  value: number;
  [key: string]: string | number;
}

export interface ChartConfig {
  title?: string;
  xAxisKey: string;
  yAxisKey: string;
  color?: string;
  showGrid?: boolean;
  showTooltip?: boolean;
  showLegend?: boolean;
}

// ============================================================================
// Theme Types
// ============================================================================

export type Theme = 'light' | 'dark' | 'system';

export interface ThemeProviderState {
  theme: Theme;
  setTheme: (theme: Theme) => void;
}
