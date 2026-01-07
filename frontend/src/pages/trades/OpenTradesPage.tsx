import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import {
  Loader2,
  AlertCircle,
  RefreshCw,
  TrendingUp,
  TrendingDown,
  Edit2,
  Eye,
  X,
  Save,
} from 'lucide-react';
import { api, getErrorMessage } from '@/services/api';
import { cn, formatCurrency, formatNumber } from '@/lib/utils';
import { toast } from '@/components/ui/toaster';
import type { Trade, TradeQuickUpdate } from '@/types';

export function OpenTradesPage() {
  const queryClient = useQueryClient();
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editForm, setEditForm] = useState<TradeQuickUpdate>({});

  // Fetch open trades
  const openTradesQuery = useQuery({
    queryKey: ['trades', 'open'],
    queryFn: () => api.get<Trade[]>('/trades/open'),
    refetchInterval: 30000, // Refetch every 30 seconds
  });

  // Quick update mutation
  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: TradeQuickUpdate }) =>
      api.patch<Trade>(`/trades/${id}/quick`, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['trades', 'open'] });
      queryClient.invalidateQueries({ queryKey: ['trades'] });
      setEditingId(null);
      setEditForm({});
      toast({ title: 'Trade updated successfully', variant: 'success' });
    },
    onError: (error) => {
      toast({
        title: 'Failed to update trade',
        description: getErrorMessage(error),
        variant: 'destructive',
      });
    },
  });

  const startEditing = (trade: Trade) => {
    setEditingId(trade.id);
    setEditForm({
      stop_loss: trade.stop_loss || undefined,
      take_profit: trade.take_profit || undefined,
      notes: trade.notes || undefined,
    });
  };

  const cancelEditing = () => {
    setEditingId(null);
    setEditForm({});
  };

  const saveEdit = (id: number) => {
    updateMutation.mutate({ id, data: editForm });
  };

  if (openTradesQuery.isLoading) {
    return (
      <div className="flex h-96 items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <Loader2 className="h-8 w-8 animate-spin text-primary" />
          <p className="text-muted-foreground">Loading open trades...</p>
        </div>
      </div>
    );
  }

  if (openTradesQuery.error) {
    return (
      <div className="flex h-96 items-center justify-center">
        <div className="flex flex-col items-center gap-4 text-center">
          <AlertCircle className="h-12 w-12 text-destructive" />
          <div>
            <h3 className="text-lg font-semibold">Failed to load open trades</h3>
            <p className="text-muted-foreground">
              {getErrorMessage(openTradesQuery.error)}
            </p>
          </div>
          <button
            onClick={() => openTradesQuery.refetch()}
            className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
          >
            <RefreshCw className="h-4 w-4" />
            Retry
          </button>
        </div>
      </div>
    );
  }

  const trades = openTradesQuery.data || [];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Open Trades</h1>
          <p className="text-muted-foreground">
            {trades.length} active position{trades.length !== 1 ? 's' : ''}
          </p>
        </div>
        <button
          onClick={() => openTradesQuery.refetch()}
          className="inline-flex items-center gap-2 rounded-lg border border-input bg-background px-3 py-2 text-sm hover:bg-muted"
        >
          <RefreshCw
            className={cn('h-4 w-4', openTradesQuery.isFetching && 'animate-spin')}
          />
          Refresh
        </button>
      </div>

      {/* Trades List */}
      {trades.length === 0 ? (
        <div className="flex h-64 flex-col items-center justify-center rounded-xl border border-dashed bg-card">
          <TrendingUp className="h-12 w-12 text-muted-foreground/50" />
          <h3 className="mt-4 text-lg font-semibold">No open trades</h3>
          <p className="text-muted-foreground">
            Your active positions will appear here
          </p>
          <Link
            to="/trades"
            className="mt-4 inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
          >
            Add New Trade
          </Link>
        </div>
      ) : (
        <div className="grid gap-4">
          {trades.map((trade) => (
            <div
              key={trade.id}
              className="rounded-xl border bg-card p-4 md:p-6 transition-colors hover:border-primary/30"
            >
              <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
                {/* Trade info */}
                <div className="flex-1">
                  <div className="flex items-center gap-3 mb-2">
                    <span className="text-xl font-bold">{trade.symbol}</span>
                    <span
                      className={cn(
                        'inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium',
                        trade.direction === 'LONG'
                          ? 'bg-profit/10 text-profit border border-profit/30'
                          : 'bg-loss/10 text-loss border border-loss/30'
                      )}
                    >
                      {trade.direction === 'LONG' ? (
                        <TrendingUp className="mr-1 h-3 w-3" />
                      ) : (
                        <TrendingDown className="mr-1 h-3 w-3" />
                      )}
                      {trade.direction}
                    </span>
                    <span className="text-xs text-muted-foreground px-2 py-0.5 rounded bg-muted">
                      {trade.market}
                    </span>
                  </div>

                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                    <div>
                      <span className="text-muted-foreground">Entry</span>
                      <p className="font-mono font-medium">
                        {formatNumber(parseFloat(trade.entry_price), 2)}
                      </p>
                    </div>
                    <div>
                      <span className="text-muted-foreground">Size</span>
                      <p className="font-mono font-medium">
                        {formatNumber(parseFloat(trade.size), 4)}
                      </p>
                    </div>
                    <div>
                      <span className="text-muted-foreground">Leverage</span>
                      <p className="font-mono font-medium">
                        {trade.leverage ? `${trade.leverage}x` : '1x'}
                      </p>
                    </div>
                    <div>
                      <span className="text-muted-foreground">Strategy</span>
                      <p className="font-medium truncate">
                        {trade.strategy_tag || '-'}
                      </p>
                    </div>
                  </div>
                </div>

                {/* Actions */}
                <div className="flex items-center gap-2">
                  {editingId === trade.id ? (
                    <>
                      <button
                        onClick={cancelEditing}
                        disabled={updateMutation.isPending}
                        className="p-2 rounded-lg border border-input hover:bg-muted"
                      >
                        <X className="h-4 w-4" />
                      </button>
                      <button
                        onClick={() => saveEdit(trade.id)}
                        disabled={updateMutation.isPending}
                        className="p-2 rounded-lg bg-primary text-primary-foreground hover:bg-primary/90"
                      >
                        {updateMutation.isPending ? (
                          <Loader2 className="h-4 w-4 animate-spin" />
                        ) : (
                          <Save className="h-4 w-4" />
                        )}
                      </button>
                    </>
                  ) : (
                    <>
                      <button
                        onClick={() => startEditing(trade)}
                        className="p-2 rounded-lg border border-input hover:bg-muted"
                        title="Quick Edit"
                      >
                        <Edit2 className="h-4 w-4" />
                      </button>
                      <Link
                        to={`/trades/${trade.id}`}
                        className="p-2 rounded-lg border border-input hover:bg-muted"
                        title="View Details"
                      >
                        <Eye className="h-4 w-4" />
                      </Link>
                    </>
                  )}
                </div>
              </div>

              {/* Editable fields */}
              <div className="mt-4 pt-4 border-t border-border">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div>
                    <label className="text-sm text-muted-foreground">Stop Loss</label>
                    {editingId === trade.id ? (
                      <input
                        type="text"
                        value={editForm.stop_loss || ''}
                        onChange={(e) =>
                          setEditForm({ ...editForm, stop_loss: e.target.value })
                        }
                        className="mt-1 w-full rounded-lg border border-input bg-background px-3 py-2 text-sm font-mono"
                        placeholder="Enter stop loss"
                      />
                    ) : (
                      <p className="font-mono font-medium text-loss">
                        {trade.stop_loss
                          ? formatNumber(parseFloat(trade.stop_loss), 2)
                          : 'Not set'}
                      </p>
                    )}
                  </div>
                  <div>
                    <label className="text-sm text-muted-foreground">Take Profit</label>
                    {editingId === trade.id ? (
                      <input
                        type="text"
                        value={editForm.take_profit || ''}
                        onChange={(e) =>
                          setEditForm({ ...editForm, take_profit: e.target.value })
                        }
                        className="mt-1 w-full rounded-lg border border-input bg-background px-3 py-2 text-sm font-mono"
                        placeholder="Enter take profit"
                      />
                    ) : (
                      <p className="font-mono font-medium text-profit">
                        {trade.take_profit
                          ? formatNumber(parseFloat(trade.take_profit), 2)
                          : 'Not set'}
                      </p>
                    )}
                  </div>
                  <div>
                    <label className="text-sm text-muted-foreground">R:R Ratio</label>
                    <p className="font-mono font-medium">
                      {trade.risk_reward_ratio
                        ? `1:${formatNumber(parseFloat(trade.risk_reward_ratio), 2)}`
                        : '-'}
                    </p>
                  </div>
                </div>

                {/* Notes */}
                {(editingId === trade.id || trade.notes) && (
                  <div className="mt-4">
                    <label className="text-sm text-muted-foreground">Notes</label>
                    {editingId === trade.id ? (
                      <textarea
                        value={editForm.notes || ''}
                        onChange={(e) =>
                          setEditForm({ ...editForm, notes: e.target.value })
                        }
                        rows={3}
                        className="mt-1 w-full rounded-lg border border-input bg-background px-3 py-2 text-sm resize-none"
                        placeholder="Add notes..."
                      />
                    ) : (
                      <p className="text-sm mt-1 text-muted-foreground">
                        {trade.notes}
                      </p>
                    )}
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default OpenTradesPage;
