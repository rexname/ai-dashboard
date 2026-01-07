import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import {
  TrendingUp,
  TrendingDown,
  Activity,
  Target,
  BarChart3,
  ArrowUpRight,
  ArrowDownRight,
  Loader2,
  AlertCircle,
  RefreshCw,
} from 'lucide-react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar,
} from 'recharts';
import { api } from '@/services/api';
import { cn, formatCurrency, formatPercent, formatNumber } from '@/lib/utils';
import type { AnalyticsSummary, PnLDataPoint, WinRateDataPoint, SymbolDistribution } from '@/types';

// Chart colors
const CHART_COLORS = [
  'hsl(217, 91%, 60%)',
  'hsl(142, 71%, 45%)',
  'hsl(0, 72%, 51%)',
  'hsl(48, 96%, 53%)',
  'hsl(262, 83%, 58%)',
  'hsl(200, 98%, 39%)',
];

export function DashboardPage() {
  const [dateRange, setDateRange] = useState(30);

  // Fetch analytics summary
  const summaryQuery = useQuery({
    queryKey: ['analytics', 'summary'],
    queryFn: () => api.get<AnalyticsSummary>('/analytics/summary'),
  });

  // Fetch PnL chart data
  const pnlChartQuery = useQuery({
    queryKey: ['analytics', 'pnl', dateRange],
    queryFn: () => api.get<PnLDataPoint[]>(`/analytics/pnl?days=${dateRange}`),
  });

  // Fetch winrate chart data
  const winrateChartQuery = useQuery({
    queryKey: ['analytics', 'winrate', dateRange],
    queryFn: () => api.get<WinRateDataPoint[]>(`/analytics/winrate?days=${dateRange}`),
  });

  // Fetch symbol distribution
  const distributionQuery = useQuery({
    queryKey: ['analytics', 'distribution'],
    queryFn: () => api.get<SymbolDistribution[]>('/analytics/distribution'),
  });

  const summary = summaryQuery.data;
  const isLoading = summaryQuery.isLoading;
  const error = summaryQuery.error;

  // Stat cards data
  const statCards = summary
    ? [
        {
          label: 'Total Trades',
          value: summary.total_trades,
          change: summary.trades_this_month,
          changeLabel: 'this month',
          icon: Activity,
          color: 'text-primary',
        },
        {
          label: 'Win Rate',
          value: `${formatNumber(parseFloat(summary.win_rate), 1)}%`,
          change: null,
          icon: Target,
          color: 'text-profit',
        },
        {
          label: 'Total P&L',
          value: formatCurrency(summary.total_pnl),
          change: parseFloat(summary.pnl_this_month),
          changeLabel: 'this month',
          icon: parseFloat(summary.total_pnl) >= 0 ? TrendingUp : TrendingDown,
          color: parseFloat(summary.total_pnl) >= 0 ? 'text-profit' : 'text-loss',
        },
        {
          label: 'Profit Factor',
          value: summary.profit_factor ? formatNumber(parseFloat(summary.profit_factor), 2) : '-',
          change: null,
          icon: BarChart3,
          color: 'text-primary',
        },
      ]
    : [];

  if (isLoading) {
    return (
      <div className="flex h-96 items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <Loader2 className="h-8 w-8 animate-spin text-primary" />
          <p className="text-muted-foreground">Loading dashboard...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex h-96 items-center justify-center">
        <div className="flex flex-col items-center gap-4 text-center">
          <AlertCircle className="h-12 w-12 text-destructive" />
          <div>
            <h3 className="text-lg font-semibold">Failed to load dashboard</h3>
            <p className="text-muted-foreground">Please try again later</p>
          </div>
          <button
            onClick={() => summaryQuery.refetch()}
            className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
          >
            <RefreshCw className="h-4 w-4" />
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold">Dashboard</h1>
          <p className="text-muted-foreground">Your trading performance at a glance</p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={dateRange}
            onChange={(e) => setDateRange(Number(e.target.value))}
            className="h-9 rounded-lg border border-input bg-background px-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
          >
            <option value={7}>Last 7 days</option>
            <option value={30}>Last 30 days</option>
            <option value={90}>Last 90 days</option>
            <option value={365}>Last year</option>
          </select>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {statCards.map((stat) => {
          const Icon = stat.icon;
          return (
            <div key={stat.label} className="stat-card">
              <div className="flex items-center justify-between">
                <span className="stat-label">{stat.label}</span>
                <Icon className={cn('h-5 w-5', stat.color)} />
              </div>
              <div className="mt-2">
                <span className={cn('stat-value', stat.color)}>{stat.value}</span>
              </div>
              {stat.change !== null && (
                <div className="mt-1 flex items-center gap-1 text-xs">
                  {stat.change >= 0 ? (
                    <ArrowUpRight className="h-3 w-3 text-profit" />
                  ) : (
                    <ArrowDownRight className="h-3 w-3 text-loss" />
                  )}
                  <span className={stat.change >= 0 ? 'text-profit' : 'text-loss'}>
                    {stat.change >= 0 ? '+' : ''}
                    {typeof stat.change === 'number' && stat.label.includes('P&L')
                      ? formatCurrency(stat.change)
                      : stat.change}
                  </span>
                  {stat.changeLabel && (
                    <span className="text-muted-foreground">{stat.changeLabel}</span>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Charts Row */}
      <div className="grid gap-6 lg:grid-cols-2">
        {/* PnL Chart */}
        <div className="rounded-xl border bg-card p-6">
          <h3 className="text-lg font-semibold mb-4">Cumulative P&L</h3>
          <div className="h-[300px]">
            {pnlChartQuery.isLoading ? (
              <div className="flex h-full items-center justify-center">
                <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
              </div>
            ) : pnlChartQuery.data && pnlChartQuery.data.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={pnlChartQuery.data}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis
                    dataKey="date"
                    tick={{ fontSize: 12 }}
                    tickFormatter={(value) => new Date(value).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}
                  />
                  <YAxis
                    tick={{ fontSize: 12 }}
                    tickFormatter={(value) => `$${(value / 1000).toFixed(1)}k`}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'hsl(var(--popover))',
                      border: '1px solid hsl(var(--border))',
                      borderRadius: '8px',
                    }}
                    formatter={(value: number) => [formatCurrency(value), 'P&L']}
                    labelFormatter={(label) => new Date(label).toLocaleDateString()}
                  />
                  <Line
                    type="monotone"
                    dataKey="cumulative_pnl"
                    stroke="hsl(var(--primary))"
                    strokeWidth={2}
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex h-full items-center justify-center text-muted-foreground">
                No data available
              </div>
            )}
          </div>
        </div>

        {/* Win Rate Chart */}
        <div className="rounded-xl border bg-card p-6">
          <h3 className="text-lg font-semibold mb-4">Win Rate Trend</h3>
          <div className="h-[300px]">
            {winrateChartQuery.isLoading ? (
              <div className="flex h-full items-center justify-center">
                <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
              </div>
            ) : winrateChartQuery.data && winrateChartQuery.data.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={winrateChartQuery.data}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis
                    dataKey="date"
                    tick={{ fontSize: 12 }}
                    tickFormatter={(value) => new Date(value).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}
                  />
                  <YAxis
                    tick={{ fontSize: 12 }}
                    domain={[0, 100]}
                    tickFormatter={(value) => `${value}%`}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'hsl(var(--popover))',
                      border: '1px solid hsl(var(--border))',
                      borderRadius: '8px',
                    }}
                    formatter={(value: number) => [`${parseFloat(String(value)).toFixed(1)}%`, 'Win Rate']}
                    labelFormatter={(label) => new Date(label).toLocaleDateString()}
                  />
                  <Bar dataKey="win_rate" fill="hsl(var(--profit))" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex h-full items-center justify-center text-muted-foreground">
                No data available
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Bottom Row */}
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Symbol Distribution */}
        <div className="rounded-xl border bg-card p-6">
          <h3 className="text-lg font-semibold mb-4">Symbol Distribution</h3>
          <div className="h-[250px]">
            {distributionQuery.isLoading ? (
              <div className="flex h-full items-center justify-center">
                <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
              </div>
            ) : distributionQuery.data && distributionQuery.data.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={distributionQuery.data.slice(0, 6)}
                    dataKey="count"
                    nameKey="symbol"
                    cx="50%"
                    cy="50%"
                    outerRadius={80}
                    label={({ symbol, percentage }) => `${symbol} (${parseFloat(percentage).toFixed(0)}%)`}
                    labelLine={false}
                  >
                    {distributionQuery.data.slice(0, 6).map((_, index) => (
                      <Cell key={`cell-${index}`} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'hsl(var(--popover))',
                      border: '1px solid hsl(var(--border))',
                      borderRadius: '8px',
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex h-full items-center justify-center text-muted-foreground">
                No data available
              </div>
            )}
          </div>
        </div>

        {/* Quick Stats */}
        <div className="rounded-xl border bg-card p-6">
          <h3 className="text-lg font-semibold mb-4">Performance Stats</h3>
          <div className="space-y-4">
            {summary && (
              <>
                <div className="flex items-center justify-between py-2 border-b border-border">
                  <span className="text-muted-foreground">Open Trades</span>
                  <span className="font-semibold">{summary.open_trades}</span>
                </div>
                <div className="flex items-center justify-between py-2 border-b border-border">
                  <span className="text-muted-foreground">Winning Trades</span>
                  <span className="font-semibold text-profit">{summary.winning_trades}</span>
                </div>
                <div className="flex items-center justify-between py-2 border-b border-border">
                  <span className="text-muted-foreground">Losing Trades</span>
                  <span className="font-semibold text-loss">{summary.losing_trades}</span>
                </div>
                <div className="flex items-center justify-between py-2 border-b border-border">
                  <span className="text-muted-foreground">Avg Win</span>
                  <span className="font-semibold text-profit">{formatCurrency(summary.average_win)}</span>
                </div>
                <div className="flex items-center justify-between py-2 border-b border-border">
                  <span className="text-muted-foreground">Avg Loss</span>
                  <span className="font-semibold text-loss">{formatCurrency(summary.average_loss)}</span>
                </div>
                <div className="flex items-center justify-between py-2">
                  <span className="text-muted-foreground">Max Drawdown</span>
                  <span className="font-semibold text-loss">{formatPercent(summary.max_drawdown_percent)}</span>
                </div>
              </>
            )}
          </div>
        </div>

        {/* Recent Activity / Quick Actions */}
        <div className="rounded-xl border bg-card p-6">
          <h3 className="text-lg font-semibold mb-4">Quick Actions</h3>
          <div className="space-y-3">
            <Link
              to="/trades"
              className="flex items-center justify-between rounded-lg border border-border p-3 hover:bg-muted transition-colors"
            >
              <span>Add New Trade</span>
              <ArrowUpRight className="h-4 w-4 text-muted-foreground" />
            </Link>
            <Link
              to="/trades/open"
              className="flex items-center justify-between rounded-lg border border-border p-3 hover:bg-muted transition-colors"
            >
              <span>View Open Trades ({summary?.open_trades || 0})</span>
              <ArrowUpRight className="h-4 w-4 text-muted-foreground" />
            </Link>
            <Link
              to="/calendar"
              className="flex items-center justify-between rounded-lg border border-border p-3 hover:bg-muted transition-colors"
            >
              <span>Trading Calendar</span>
              <ArrowUpRight className="h-4 w-4 text-muted-foreground" />
            </Link>
          </div>

          {/* Streak indicator */}
          {summary && summary.current_streak !== 0 && (
            <div className="mt-4 p-3 rounded-lg bg-muted">
              <div className="flex items-center gap-2">
                {summary.current_streak > 0 ? (
                  <>
                    <TrendingUp className="h-5 w-5 text-profit" />
                    <span className="font-medium">
                      {summary.current_streak} trade winning streak
                    </span>
                  </>
                ) : (
                  <>
                    <TrendingDown className="h-5 w-5 text-loss" />
                    <span className="font-medium">
                      {Math.abs(summary.current_streak)} trade losing streak
                    </span>
                  </>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default DashboardPage;
