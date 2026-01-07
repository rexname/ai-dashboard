import { useParams, Link, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  ArrowLeft,
  Loader2,
  AlertCircle,
  Edit,
  Trash2,
  Sparkles,
  TrendingUp,
  TrendingDown,
  Calendar,
  Clock,
  DollarSign,
  Target,
  AlertTriangle,
  FileText,
} from 'lucide-react';
import { api, getErrorMessage } from '@/services/api';
import { cn, formatCurrency, formatPercent, formatDateTime, getResultBadgeClass } from '@/lib/utils';
import { toast } from '@/components/ui/toaster';
import type { Trade, AIInsightResponse } from '@/types';

export function TradeDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  // Fetch trade details
  const tradeQuery = useQuery({
    queryKey: ['trades', id],
    queryFn: () => api.get<Trade>(`/trades/${id}`),
    enabled: !!id,
  });

  // Generate AI insight mutation
  const insightMutation = useMutation({
    mutationFn: () =>
      api.post<AIInsightResponse>(`/ai/insight/${id}`, {
        include_market_context: true,
        include_psychology: true,
        include_improvement: true,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['trades', id] });
      toast({
        title: 'AI Insight Generated',
        description: 'The trade has been analyzed by AI.',
        variant: 'success',
      });
    },
    onError: (error) => {
      toast({
        title: 'Failed to generate insight',
        description: getErrorMessage(error),
        variant: 'destructive',
      });
    },
  });

  // Delete trade mutation
  const deleteMutation = useMutation({
    mutationFn: () => api.delete(`/trades/${id}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['trades'] });
      toast({
        title: 'Trade Deleted',
        description: 'The trade has been removed.',
        variant: 'success',
      });
      navigate('/trades');
    },
    onError: (error) => {
      toast({
        title: 'Failed to delete trade',
        description: getErrorMessage(error),
        variant: 'destructive',
      });
    },
  });

  const trade = tradeQuery.data;

  if (tradeQuery.isLoading) {
    return (
      <div className="flex h-96 items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <Loader2 className="h-8 w-8 animate-spin text-primary" />
          <p className="text-muted-foreground">Loading trade details...</p>
        </div>
      </div>
    );
  }

  if (tradeQuery.error || !trade) {
    return (
      <div className="flex h-96 items-center justify-center">
        <div className="flex flex-col items-center gap-4 text-center">
          <AlertCircle className="h-12 w-12 text-destructive" />
          <div>
            <h3 className="text-lg font-semibold">Trade not found</h3>
            <p className="text-muted-foreground">The requested trade could not be found.</p>
          </div>
          <Link
            to="/trades"
            className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to Trades
          </Link>
        </div>
      </div>
    );
  }

  const isOpen = trade.status === 'OPEN';
  const isProfitable = trade.pnl && parseFloat(trade.pnl) > 0;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-4">
          <Link
            to="/trades"
            className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-border hover:bg-muted transition-colors"
          >
            <ArrowLeft className="h-5 w-5" />
          </Link>
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-bold">{trade.symbol}</h1>
              <span
                className={cn(
                  'inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium',
                  trade.direction === 'LONG' ? 'direction-long' : 'direction-short'
                )}
              >
                {trade.direction}
              </span>
              <span
                className={cn(
                  'inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium',
                  getResultBadgeClass(trade.pnl)
                )}
              >
                {isOpen ? 'OPEN' : trade.pnl && parseFloat(trade.pnl) > 0 ? 'WIN' : parseFloat(trade.pnl || '0') < 0 ? 'LOSS' : 'BREAKEVEN'}
              </span>
            </div>
            <p className="text-muted-foreground">{trade.market} • {trade.timeframe || 'N/A'}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => insightMutation.mutate()}
            disabled={insightMutation.isPending}
            className="inline-flex items-center gap-2 rounded-lg border border-border px-4 py-2 text-sm font-medium hover:bg-muted transition-colors disabled:opacity-50"
          >
            {insightMutation.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Sparkles className="h-4 w-4" />
            )}
            AI Insight
          </button>
          <button
            onClick={() => {
              if (confirm('Are you sure you want to delete this trade?')) {
                deleteMutation.mutate();
              }
            }}
            disabled={deleteMutation.isPending}
            className="inline-flex items-center gap-2 rounded-lg border border-destructive/50 px-4 py-2 text-sm font-medium text-destructive hover:bg-destructive/10 transition-colors disabled:opacity-50"
          >
            <Trash2 className="h-4 w-4" />
            Delete
          </button>
        </div>
      </div>

      {/* Main Content Grid */}
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Trade Details */}
        <div className="lg:col-span-2 space-y-6">
          {/* Price & PnL Card */}
          <div className="rounded-xl border bg-card p-6">
            <h3 className="text-lg font-semibold mb-4">Trade Details</h3>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="space-y-1">
                <p className="text-sm text-muted-foreground">Entry Price</p>
                <p className="text-lg font-semibold font-mono">{formatCurrency(trade.entry_price)}</p>
              </div>
              <div className="space-y-1">
                <p className="text-sm text-muted-foreground">Exit Price</p>
                <p className="text-lg font-semibold font-mono">
                  {trade.exit_price ? formatCurrency(trade.exit_price) : '-'}
                </p>
              </div>
              <div className="space-y-1">
                <p className="text-sm text-muted-foreground">Size</p>
                <p className="text-lg font-semibold font-mono">{trade.size}</p>
              </div>
              <div className="space-y-1">
                <p className="text-sm text-muted-foreground">Leverage</p>
                <p className="text-lg font-semibold font-mono">{trade.leverage || '1'}x</p>
              </div>
            </div>

            <div className="mt-6 pt-6 border-t border-border grid gap-4 sm:grid-cols-3">
              <div className="space-y-1">
                <p className="text-sm text-muted-foreground">P&L</p>
                <p className={cn('text-2xl font-bold font-mono', isProfitable ? 'text-profit' : trade.pnl ? 'text-loss' : '')}>
                  {trade.pnl ? formatCurrency(trade.pnl) : '-'}
                </p>
              </div>
              <div className="space-y-1">
                <p className="text-sm text-muted-foreground">P&L %</p>
                <p className={cn('text-2xl font-bold font-mono', isProfitable ? 'text-profit' : trade.pnl ? 'text-loss' : '')}>
                  {trade.pnl_percent ? formatPercent(trade.pnl_percent) : '-'}
                </p>
              </div>
              <div className="space-y-1">
                <p className="text-sm text-muted-foreground">Fees</p>
                <p className="text-lg font-semibold font-mono">{formatCurrency(trade.fees)}</p>
              </div>
            </div>
          </div>

          {/* Risk Management */}
          <div className="rounded-xl border bg-card p-6">
            <h3 className="text-lg font-semibold mb-4">Risk Management</h3>
            <div className="grid gap-4 sm:grid-cols-3">
              <div className="flex items-center gap-3 p-3 rounded-lg bg-muted/50">
                <AlertTriangle className="h-5 w-5 text-loss" />
                <div>
                  <p className="text-sm text-muted-foreground">Stop Loss</p>
                  <p className="font-semibold font-mono">
                    {trade.stop_loss ? formatCurrency(trade.stop_loss) : 'Not set'}
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-3 p-3 rounded-lg bg-muted/50">
                <Target className="h-5 w-5 text-profit" />
                <div>
                  <p className="text-sm text-muted-foreground">Take Profit</p>
                  <p className="font-semibold font-mono">
                    {trade.take_profit ? formatCurrency(trade.take_profit) : 'Not set'}
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-3 p-3 rounded-lg bg-muted/50">
                <TrendingUp className="h-5 w-5 text-primary" />
                <div>
                  <p className="text-sm text-muted-foreground">Risk/Reward</p>
                  <p className="font-semibold font-mono">
                    {trade.risk_reward_ratio ? `1:${trade.risk_reward_ratio}` : 'N/A'}
                  </p>
                </div>
              </div>
            </div>
          </div>

          {/* Notes */}
          {trade.notes && (
            <div className="rounded-xl border bg-card p-6">
              <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                <FileText className="h-5 w-5" />
                Notes
              </h3>
              <p className="text-muted-foreground whitespace-pre-wrap">{trade.notes}</p>
            </div>
          )}

          {/* AI Insight */}
          {trade.ai_insight && (
            <div className="rounded-xl border bg-card p-6">
              <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                <Sparkles className="h-5 w-5 text-primary" />
                AI Insight
              </h3>
              <p className="text-muted-foreground whitespace-pre-wrap">{trade.ai_insight}</p>
            </div>
          )}
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* Metadata */}
          <div className="rounded-xl border bg-card p-6">
            <h3 className="text-lg font-semibold mb-4">Metadata</h3>
            <div className="space-y-4">
              <div className="flex items-center gap-3">
                <Calendar className="h-5 w-5 text-muted-foreground" />
                <div>
                  <p className="text-sm text-muted-foreground">Opened</p>
                  <p className="font-medium">{formatDateTime(trade.date_open)}</p>
                </div>
              </div>
              {trade.date_close && (
                <div className="flex items-center gap-3">
                  <Clock className="h-5 w-5 text-muted-foreground" />
                  <div>
                    <p className="text-sm text-muted-foreground">Closed</p>
                    <p className="font-medium">{formatDateTime(trade.date_close)}</p>
                  </div>
                </div>
              )}
              {trade.strategy_tag && (
                <div>
                  <p className="text-sm text-muted-foreground mb-1">Strategy</p>
                  <span className="inline-flex items-center rounded-full bg-primary/10 px-2.5 py-0.5 text-xs font-medium text-primary">
                    {trade.strategy_tag}
                  </span>
                </div>
              )}
              {trade.setup_type && (
                <div>
                  <p className="text-sm text-muted-foreground mb-1">Setup Type</p>
                  <p className="font-medium">{trade.setup_type}</p>
                </div>
              )}
              {trade.emotion_tag && (
                <div>
                  <p className="text-sm text-muted-foreground mb-1">Emotion</p>
                  <span className="inline-flex items-center rounded-full bg-neutral/10 px-2.5 py-0.5 text-xs font-medium text-neutral">
                    {trade.emotion_tag}
                  </span>
                </div>
              )}
            </div>
          </div>

          {/* Screenshot */}
          {trade.screenshot_url && (
            <div className="rounded-xl border bg-card p-6">
              <h3 className="text-lg font-semibold mb-4">Screenshot</h3>
              <a
                href={trade.screenshot_url}
                target="_blank"
                rel="noopener noreferrer"
                className="block rounded-lg overflow-hidden border border-border hover:opacity-80 transition-opacity"
              >
                <img
                  src={trade.screenshot_url}
                  alt="Trade screenshot"
                  className="w-full h-auto"
                />
              </a>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default TradeDetailPage;
