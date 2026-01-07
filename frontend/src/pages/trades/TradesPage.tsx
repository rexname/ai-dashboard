import { useState, useEffect, useRef } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Plus,
  Search,
  Filter,
  ChevronLeft,
  ChevronRight,
  Loader2,
  AlertCircle,
  TrendingUp,
  TrendingDown,
  MoreHorizontal,
} from "lucide-react";
import { api } from "@/services/api";
import {
  cn,
  formatCurrency,
  formatPercent,
  formatDateTime,
  getResultBadgeClass,
} from "@/lib/utils";
import type {
  TradeListResponse,
  Trade,
  TradeStatus,
  MarketType,
  TradeDirection,
} from "@/types";

export function TradesPage() {
  const [page, setPage] = useState(1);
  const [pageSize] = useState(20);
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<TradeStatus | "">("");
  const [showAddModal, setShowAddModal] = useState(false);

  const [form, setForm] = useState({
    symbol: "",
    market: "",
    direction: "",
    entry_price: "",
    size: "",
    leverage: "",
    fees: "",
    stop_loss: "",
    take_profit: "",
    strategy_tag: "",
    setup_type: "",
    timeframe: "",
    notes: "",
    emotion_tag: "",
    screenshot_url: "",
  });

  const [formErrors, setFormErrors] = useState<{ [key: string]: string }>({});
  const [formLoading, setFormLoading] = useState(false);
  const [formSuccess, setFormSuccess] = useState("");
  const [formError, setFormError] = useState("");

  // Suggestions for autocomplete fields
  const [strategySuggestions, setStrategySuggestions] = useState<string[]>([]);
  const [showStrategyDropdown, setShowStrategyDropdown] = useState(false);
  const strategyInputRef = useRef<HTMLInputElement>(null);

  const [setupTypeSuggestions, setSetupTypeSuggestions] = useState<string[]>(
    [],
  );
  const [showSetupTypeDropdown, setShowSetupTypeDropdown] = useState(false);
  const setupTypeInputRef = useRef<HTMLInputElement>(null);

  const [emotionTagSuggestions, setEmotionTagSuggestions] = useState<string[]>(
    [],
  );
  const [showEmotionTagDropdown, setShowEmotionTagDropdown] = useState(false);
  const emotionTagInputRef = useRef<HTMLInputElement>(null);

  const [timeframeSuggestions, setTimeframeSuggestions] = useState<string[]>(
    [],
  );
  const [showTimeframeDropdown, setShowTimeframeDropdown] = useState(false);
  const timeframeInputRef = useRef<HTMLInputElement>(null);

  // Build query params
  const queryParams = new URLSearchParams({
    page: page.toString(),
    page_size: pageSize.toString(),
  });

  if (statusFilter) {
    queryParams.set("status", statusFilter);
  }

  // Fetch trades
  const tradesQuery = useQuery({
    queryKey: ["trades", page, pageSize, statusFilter],
    queryFn: () =>
      api.get<TradeListResponse>(`/trades?${queryParams.toString()}`),
  });

  const trades = tradesQuery.data?.trades || [];
  const totalPages = tradesQuery.data?.total_pages || 1;
  const total = tradesQuery.data?.total || 0;

  // Filter trades by search locally
  const filteredTrades = searchQuery
    ? trades.filter(
        (trade) =>
          trade.symbol.toLowerCase().includes(searchQuery.toLowerCase()) ||
          trade.strategy_tag?.toLowerCase().includes(searchQuery.toLowerCase()),
      )
    : trades;

  const getDirectionBadge = (direction: TradeDirection) => {
    return direction === "LONG" ? "direction-long" : "direction-short";
  };

  const getStatusBadge = (status: TradeStatus) => {
    return status === "OPEN" ? "badge-open" : "bg-muted text-muted-foreground";
  };

  useEffect(() => {
    if (showAddModal) {
      api
        .get<string[]>("/trades/strategies")
        .then((data) => {
          setStrategySuggestions(Array.isArray(data) ? data : []);
        })
        .catch(() => setStrategySuggestions([]));
      api
        .get<string[]>("/trades/setup-types")
        .then((data) => {
          setSetupTypeSuggestions(Array.isArray(data) ? data : []);
        })
        .catch(() => setSetupTypeSuggestions([]));
      api
        .get<string[]>("/trades/emotion-tags")
        .then((data) => {
          setEmotionTagSuggestions(Array.isArray(data) ? data : []);
        })
        .catch(() => setEmotionTagSuggestions([]));
      api
        .get<string[]>("/trades/timeframes")
        .then((data) => {
          setTimeframeSuggestions(Array.isArray(data) ? data : []);
        })
        .catch(() => setTimeframeSuggestions([]));
    }
  }, [showAddModal]);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold">Trades</h1>
          <p className="text-muted-foreground">
            Manage and track all your trading positions
          </p>
        </div>
        <button
          onClick={() => setShowAddModal(true)}
          className="inline-flex items-center justify-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-primary-foreground hover:bg-primary/90 transition-colors"
        >
          <Plus className="h-4 w-4" />
          Add Trade
        </button>
      </div>

      {/* Filters */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center">
        {/* Search */}
        <div className="relative flex-1 max-w-md">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <input
            type="text"
            placeholder="Search by symbol or strategy..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="h-10 w-full rounded-lg border border-input bg-background pl-10 pr-4 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring"
          />
        </div>

        {/* Status filter */}
        <select
          value={statusFilter}
          onChange={(e) => {
            setStatusFilter(e.target.value as TradeStatus | "");
            setPage(1);
          }}
          className="h-10 rounded-lg border border-input bg-background px-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring"
        >
          <option value="">All Status</option>
          <option value="OPEN">Open</option>
          <option value="CLOSED">Closed</option>
        </select>
      </div>

      {/* Table */}
      <div className="rounded-xl border bg-card overflow-hidden">
        {tradesQuery.isLoading ? (
          <div className="flex h-64 items-center justify-center">
            <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
          </div>
        ) : tradesQuery.error ? (
          <div className="flex h-64 flex-col items-center justify-center gap-2">
            <AlertCircle className="h-8 w-8 text-destructive" />
            <p className="text-muted-foreground">Failed to load trades</p>
            <button
              onClick={() => tradesQuery.refetch()}
              className="text-sm text-primary hover:underline"
            >
              Try again
            </button>
          </div>
        ) : filteredTrades.length === 0 ? (
          <div className="flex h-64 flex-col items-center justify-center gap-2">
            <TrendingUp className="h-8 w-8 text-muted-foreground" />
            <p className="text-muted-foreground">
              {searchQuery || statusFilter
                ? "No trades match your filters"
                : "No trades yet"}
            </p>
            {!searchQuery && !statusFilter && (
              <button
                onClick={() => setShowAddModal(true)}
                className="text-sm text-primary hover:underline"
              >
                Add your first trade
              </button>
            )}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="data-table">
              <thead>
                <tr className="border-b border-border bg-muted/50">
                  <th>Symbol</th>
                  <th>Direction</th>
                  <th>Status</th>
                  <th>Entry</th>
                  <th>Exit</th>
                  <th>Size</th>
                  <th>P&L</th>
                  <th>Date</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {filteredTrades.map((trade) => (
                  <tr key={trade.id}>
                    <td>
                      <Link
                        to={`/trades/${trade.id}`}
                        className="font-medium hover:text-primary"
                      >
                        {trade.symbol}
                      </Link>
                      <div className="text-xs text-muted-foreground">
                        {trade.market}
                      </div>
                    </td>
                    <td>
                      <span
                        className={cn(
                          "inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium border",
                          getDirectionBadge(trade.direction),
                        )}
                      >
                        {trade.direction === "LONG" ? (
                          <TrendingUp className="h-3 w-3" />
                        ) : (
                          <TrendingDown className="h-3 w-3" />
                        )}
                        {trade.direction}
                      </span>
                    </td>
                    <td>
                      <span
                        className={cn(
                          "inline-flex rounded-full px-2 py-0.5 text-xs font-medium border",
                          getStatusBadge(trade.status),
                        )}
                      >
                        {trade.status}
                      </span>
                    </td>
                    <td className="font-mono text-sm">
                      {formatCurrency(trade.entry_price)}
                    </td>
                    <td className="font-mono text-sm">
                      {trade.exit_price
                        ? formatCurrency(trade.exit_price)
                        : "-"}
                    </td>
                    <td className="font-mono text-sm">{trade.size}</td>
                    <td>
                      {trade.pnl ? (
                        <div>
                          <span
                            className={cn(
                              "font-mono font-semibold",
                              parseFloat(trade.pnl) >= 0
                                ? "text-profit"
                                : "text-loss",
                            )}
                          >
                            {formatCurrency(trade.pnl)}
                          </span>
                          <div
                            className={cn(
                              "text-xs",
                              parseFloat(trade.pnl_percent || "0") >= 0
                                ? "text-profit"
                                : "text-loss",
                            )}
                          >
                            {formatPercent(trade.pnl_percent)}
                          </div>
                        </div>
                      ) : (
                        <span className="text-muted-foreground">-</span>
                      )}
                    </td>
                    <td className="text-sm text-muted-foreground">
                      {formatDateTime(trade.date_open)}
                    </td>
                    <td>
                      <Link
                        to={`/trades/${trade.id}`}
                        className="inline-flex h-8 w-8 items-center justify-center rounded-md hover:bg-muted"
                      >
                        <MoreHorizontal className="h-4 w-4" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="flex items-center justify-between border-t border-border px-4 py-3">
            <p className="text-sm text-muted-foreground">
              Showing {(page - 1) * pageSize + 1} to{" "}
              {Math.min(page * pageSize, total)} of {total} trades
            </p>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setPage(page - 1)}
                disabled={page === 1}
                className="inline-flex h-8 w-8 items-center justify-center rounded-md border border-input hover:bg-muted disabled:opacity-50 disabled:pointer-events-none"
              >
                <ChevronLeft className="h-4 w-4" />
              </button>
              <span className="text-sm">
                Page {page} of {totalPages}
              </span>
              <button
                onClick={() => setPage(page + 1)}
                disabled={page === totalPages}
                className="inline-flex h-8 w-8 items-center justify-center rounded-md border border-input hover:bg-muted disabled:opacity-50 disabled:pointer-events-none"
              >
                <ChevronRight className="h-4 w-4" />
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Add Trade Modal - Full Implementation */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
          <div className="w-full max-w-lg rounded-xl bg-card p-6 shadow-lg">
            <h2 className="text-xl font-semibold mb-4">Add New Trade</h2>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                setFormSuccess("");
                setFormError("");
                const errors: { [key: string]: string } = {};
                // Validation
                if (!form.symbol || form.symbol.length > 20)
                  errors.symbol = "Symbol required, max 20 chars";
                if (!form.market) errors.market = "Market required";
                if (!form.direction) errors.direction = "Direction required";
                if (
                  !form.entry_price ||
                  isNaN(Number(form.entry_price)) ||
                  Number(form.entry_price) <= 0
                )
                  errors.entry_price = "Entry price required, must be > 0";
                if (
                  !form.size ||
                  isNaN(Number(form.size)) ||
                  Number(form.size) <= 0
                )
                  errors.size = "Size required, must be > 0";
                if (form.strategy_tag && form.strategy_tag.length > 50)
                  errors.strategy_tag = "Max 50 chars";
                if (form.setup_type && form.setup_type.length > 50)
                  errors.setup_type = "Max 50 chars";
                if (form.timeframe && form.timeframe.length > 20)
                  errors.timeframe = "Max 20 chars";
                if (form.emotion_tag && form.emotion_tag.length > 50)
                  errors.emotion_tag = "Max 50 chars";
                if (form.screenshot_url && form.screenshot_url.length > 500)
                  errors.screenshot_url = "Max 500 chars";
                setFormErrors(errors);
                if (Object.keys(errors).length > 0) return;

                setFormLoading(true);
                try {
                  await api.post("/trades", {
                    symbol: form.symbol,
                    market: form.market,
                    direction: form.direction,
                    entry_price: Number(form.entry_price),
                    size: Number(form.size),
                    leverage: form.leverage ? Number(form.leverage) : 1,
                    fees: form.fees ? Number(form.fees) : 0,
                    stop_loss: form.stop_loss
                      ? Number(form.stop_loss)
                      : undefined,
                    take_profit: form.take_profit
                      ? Number(form.take_profit)
                      : undefined,
                    strategy_tag: form.strategy_tag || undefined,
                    setup_type: form.setup_type || undefined,
                    timeframe: form.timeframe || undefined,
                    notes: form.notes || undefined,
                    emotion_tag: form.emotion_tag || undefined,
                    screenshot_url: form.screenshot_url || undefined,
                  });
                  setFormSuccess("Trade added successfully");
                  setShowAddModal(false);
                  setShowStrategyDropdown(false);
                  setShowSetupTypeDropdown(false);
                  setShowEmotionTagDropdown(false);
                  setForm({
                    symbol: "",
                    market: "",
                    direction: "",
                    entry_price: "",
                    size: "",
                    leverage: "",
                    fees: "",
                    stop_loss: "",
                    take_profit: "",
                    strategy_tag: "",
                    setup_type: "",
                    timeframe: "",
                    notes: "",
                    emotion_tag: "",
                    screenshot_url: "",
                  });
                  tradesQuery.refetch();
                } catch (err: any) {
                  setFormError(
                    err?.response?.data?.detail || "Failed to add trade",
                  );
                } finally {
                  setFormLoading(false);
                }
              }}
              className="space-y-4"
            >
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium mb-1">
                    Symbol <span className="text-destructive">*</span>
                  </label>
                  <input
                    type="text"
                    value={form.symbol}
                    maxLength={20}
                    onChange={(e) =>
                      setForm({ ...form, symbol: e.target.value.toUpperCase() })
                    }
                    className="w-full rounded-lg border border-input px-3 py-2 text-sm bg-card text-foreground"
                  />
                  {formErrors.symbol && (
                    <div className="text-xs text-destructive">
                      {formErrors.symbol}
                    </div>
                  )}
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">
                    Market <span className="text-destructive">*</span>
                  </label>
                  <select
                    value={form.market}
                    onChange={(e) =>
                      setForm({ ...form, market: e.target.value })
                    }
                    className="w-full rounded-lg border border-input px-3 py-2 text-sm bg-card text-foreground"
                  >
                    <option value="">Select Market</option>
                    <option value="CRYPTO">CRYPTO</option>
                    <option value="FOREX">FOREX</option>
                    <option value="STOCK">STOCK</option>
                    <option value="COMMODITY">COMMODITY</option>
                  </select>
                  {formErrors.market && (
                    <div className="text-xs text-destructive">
                      {formErrors.market}
                    </div>
                  )}
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">
                    Direction <span className="text-destructive">*</span>
                  </label>
                  <select
                    value={form.direction}
                    onChange={(e) =>
                      setForm({ ...form, direction: e.target.value })
                    }
                    className="w-full rounded-lg border border-input px-3 py-2 text-sm bg-card text-foreground"
                  >
                    <option value="">Select Direction</option>
                    <option value="LONG">LONG</option>
                    <option value="SHORT">SHORT</option>
                  </select>
                  {formErrors.direction && (
                    <div className="text-xs text-destructive">
                      {formErrors.direction}
                    </div>
                  )}
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">
                    Entry Price <span className="text-destructive">*</span>
                  </label>
                  <input
                    type="number"
                    value={form.entry_price}
                    min={0}
                    step="any"
                    onChange={(e) =>
                      setForm({ ...form, entry_price: e.target.value })
                    }
                    className="w-full rounded-lg border border-input px-3 py-2 text-sm bg-card text-foreground hide-number-spin"
                  />
                  {formErrors.entry_price && (
                    <div className="text-xs text-destructive">
                      {formErrors.entry_price}
                    </div>
                  )}
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">
                    Size <span className="text-destructive">*</span>
                  </label>
                  <input
                    type="number"
                    value={form.size}
                    min={0}
                    step="any"
                    onChange={(e) => setForm({ ...form, size: e.target.value })}
                    className="w-full rounded-lg border border-input px-3 py-2 text-sm bg-card text-foreground hide-number-spin"
                  />
                  {formErrors.size && (
                    <div className="text-xs text-destructive">
                      {formErrors.size}
                    </div>
                  )}
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">
                    Leverage
                  </label>
                  <input
                    type="number"
                    value={form.leverage}
                    min={1}
                    step="any"
                    onChange={(e) =>
                      setForm({ ...form, leverage: e.target.value })
                    }
                    className="w-full rounded-lg border border-input px-3 py-2 text-sm bg-card text-foreground hide-number-spin"
                    placeholder="1"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Fees</label>
                  <input
                    type="number"
                    value={form.fees}
                    min={0}
                    step="any"
                    onChange={(e) => setForm({ ...form, fees: e.target.value })}
                    className="w-full rounded-lg border border-input px-3 py-2 text-sm bg-card text-foreground hide-number-spin"
                    placeholder="0"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">
                    Stop Loss
                  </label>
                  <input
                    type="number"
                    value={form.stop_loss}
                    min={0}
                    step="any"
                    onChange={(e) =>
                      setForm({ ...form, stop_loss: e.target.value })
                    }
                    className="w-full rounded-lg border border-input px-3 py-2 text-sm bg-card text-foreground hide-number-spin"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">
                    Take Profit
                  </label>
                  <input
                    type="number"
                    value={form.take_profit}
                    min={0}
                    step="any"
                    onChange={(e) =>
                      setForm({ ...form, take_profit: e.target.value })
                    }
                    className="w-full rounded-lg border border-input px-3 py-2 text-sm bg-card text-foreground hide-number-spin"
                  />
                </div>
                <div className="relative">
                  <label className="block text-sm font-medium mb-1">
                    Strategy Tag
                  </label>
                  <input
                    ref={strategyInputRef}
                    type="text"
                    value={form.strategy_tag}
                    maxLength={50}
                    autoComplete="off"
                    onFocus={() => {
                      if (strategySuggestions.length > 0)
                        setShowStrategyDropdown(true);
                    }}
                    onBlur={() =>
                      setTimeout(() => setShowStrategyDropdown(false), 120)
                    }
                    onChange={(e) => {
                      setForm({ ...form, strategy_tag: e.target.value });
                      if (strategySuggestions.length > 0)
                        setShowStrategyDropdown(true);
                    }}
                    className="w-full rounded-lg border border-input px-3 py-2 text-sm bg-card text-foreground"
                  />
                  {showStrategyDropdown && strategySuggestions.length > 0 && (
                    <div className="absolute z-10 mt-1 w-full rounded-lg border border-input bg-card text-foreground shadow-lg max-h-40 overflow-auto">
                      {strategySuggestions
                        .filter(
                          (s) =>
                            s &&
                            (!form.strategy_tag ||
                              s
                                .toLowerCase()
                                .includes(form.strategy_tag.toLowerCase())) &&
                            s !== form.strategy_tag,
                        )
                        .map((s) => (
                          <div
                            key={s}
                            className="px-3 py-2 cursor-pointer hover:bg-muted text-sm text-foreground"
                            onMouseDown={() => {
                              setForm({ ...form, strategy_tag: s });
                              setShowStrategyDropdown(false);
                              setTimeout(() => {
                                strategyInputRef.current?.blur();
                              }, 0);
                            }}
                          >
                            {s}
                          </div>
                        ))}
                      {strategySuggestions.filter(
                        (s) =>
                          s &&
                          (!form.strategy_tag ||
                            s
                              .toLowerCase()
                              .includes(form.strategy_tag.toLowerCase())) &&
                          s !== form.strategy_tag,
                      ).length === 0 && (
                        <div className="px-3 py-2 text-muted-foreground text-sm bg-card">
                          No suggestions
                        </div>
                      )}
                    </div>
                  )}
                  {formErrors.strategy_tag && (
                    <div className="text-xs text-destructive">
                      {formErrors.strategy_tag}
                    </div>
                  )}
                </div>
                <div className="relative">
                  <label className="block text-sm font-medium mb-1">
                    Setup Type
                  </label>
                  <input
                    ref={setupTypeInputRef}
                    type="text"
                    value={form.setup_type}
                    maxLength={50}
                    autoComplete="off"
                    onFocus={() => {
                      if (setupTypeSuggestions.length > 0)
                        setShowSetupTypeDropdown(true);
                    }}
                    onBlur={() =>
                      setTimeout(() => setShowSetupTypeDropdown(false), 120)
                    }
                    onChange={(e) => {
                      setForm({ ...form, setup_type: e.target.value });
                      if (setupTypeSuggestions.length > 0)
                        setShowSetupTypeDropdown(true);
                    }}
                    className="w-full rounded-lg border border-input px-3 py-2 text-sm bg-card text-foreground"
                  />
                  {showSetupTypeDropdown && setupTypeSuggestions.length > 0 && (
                    <div className="absolute z-10 mt-1 w-full rounded-lg border border-input bg-card text-foreground shadow-lg max-h-40 overflow-auto">
                      {setupTypeSuggestions
                        .filter(
                          (s) =>
                            s &&
                            (!form.setup_type ||
                              s
                                .toLowerCase()
                                .includes(form.setup_type.toLowerCase())) &&
                            s !== form.setup_type,
                        )
                        .map((s) => (
                          <div
                            key={s}
                            className="px-3 py-2 cursor-pointer hover:bg-muted text-sm text-foreground"
                            onMouseDown={() => {
                              setForm({ ...form, setup_type: s });
                              setShowSetupTypeDropdown(false);
                              setTimeout(() => {
                                setupTypeInputRef.current?.blur();
                              }, 0);
                            }}
                          >
                            {s}
                          </div>
                        ))}
                      {setupTypeSuggestions.filter(
                        (s) =>
                          s &&
                          (!form.setup_type ||
                            s
                              .toLowerCase()
                              .includes(form.setup_type.toLowerCase())) &&
                          s !== form.setup_type,
                      ).length === 0 && (
                        <div className="px-3 py-2 text-muted-foreground text-sm bg-card">
                          No suggestions
                        </div>
                      )}
                    </div>
                  )}
                  {formErrors.setup_type && (
                    <div className="text-xs text-destructive">
                      {formErrors.setup_type}
                    </div>
                  )}
                </div>
                <div className="relative">
                  <label className="block text-sm font-medium mb-1">
                    Timeframe
                  </label>
                  <input
                    ref={timeframeInputRef}
                    type="text"
                    value={form.timeframe}
                    maxLength={20}
                    autoComplete="off"
                    onFocus={() => {
                      if (timeframeSuggestions.length > 0)
                        setShowTimeframeDropdown(true);
                    }}
                    onBlur={() =>
                      setTimeout(() => setShowTimeframeDropdown(false), 120)
                    }
                    onChange={(e) => {
                      setForm({ ...form, timeframe: e.target.value });
                      if (timeframeSuggestions.length > 0)
                        setShowTimeframeDropdown(true);
                    }}
                    className="w-full rounded-lg border border-input px-3 py-2 text-sm bg-card text-foreground"
                  />
                  {showTimeframeDropdown && timeframeSuggestions.length > 0 && (
                    <div className="absolute z-10 mt-1 w-full rounded-lg border border-input bg-card text-foreground shadow-lg max-h-40 overflow-auto">
                      {timeframeSuggestions
                        .filter(
                          (s) =>
                            s &&
                            (!form.timeframe ||
                              s
                                .toLowerCase()
                                .includes(form.timeframe.toLowerCase())) &&
                            s !== form.timeframe,
                        )
                        .map((s) => (
                          <div
                            key={s}
                            className="px-3 py-2 cursor-pointer hover:bg-muted text-sm text-foreground"
                            onMouseDown={() => {
                              setForm({ ...form, timeframe: s });
                              setShowTimeframeDropdown(false);
                              setTimeout(() => {
                                timeframeInputRef.current?.blur();
                              }, 0);
                            }}
                          >
                            {s}
                          </div>
                        ))}
                      {timeframeSuggestions.filter(
                        (s) =>
                          s &&
                          (!form.timeframe ||
                            s
                              .toLowerCase()
                              .includes(form.timeframe.toLowerCase())) &&
                          s !== form.timeframe,
                      ).length === 0 && (
                        <div className="px-3 py-2 text-muted-foreground text-sm bg-card">
                          No suggestions
                        </div>
                      )}
                    </div>
                  )}
                  {formErrors.timeframe && (
                    <div className="text-xs text-destructive">
                      {formErrors.timeframe}
                    </div>
                  )}
                </div>
                <div className="relative">
                  <label className="block text-sm font-medium mb-1">
                    Emotion Tag
                  </label>
                  <input
                    ref={emotionTagInputRef}
                    type="text"
                    value={form.emotion_tag}
                    maxLength={50}
                    autoComplete="off"
                    onFocus={() => {
                      if (emotionTagSuggestions.length > 0)
                        setShowEmotionTagDropdown(true);
                    }}
                    onBlur={() =>
                      setTimeout(() => setShowEmotionTagDropdown(false), 120)
                    }
                    onChange={(e) => {
                      setForm({ ...form, emotion_tag: e.target.value });
                      if (emotionTagSuggestions.length > 0)
                        setShowEmotionTagDropdown(true);
                    }}
                    className="w-full rounded-lg border border-input px-3 py-2 text-sm bg-card text-foreground"
                  />
                  {showEmotionTagDropdown &&
                    emotionTagSuggestions.length > 0 && (
                      <div className="absolute z-10 mt-1 w-full rounded-lg border border-input bg-card text-foreground shadow-lg max-h-40 overflow-auto">
                        {emotionTagSuggestions
                          .filter(
                            (s) =>
                              s &&
                              (!form.emotion_tag ||
                                s
                                  .toLowerCase()
                                  .includes(form.emotion_tag.toLowerCase())) &&
                              s !== form.emotion_tag,
                          )
                          .map((s) => (
                            <div
                              key={s}
                              className="px-3 py-2 cursor-pointer hover:bg-muted text-sm text-foreground"
                              onMouseDown={() => {
                                setForm({ ...form, emotion_tag: s });
                                setShowEmotionTagDropdown(false);
                                setTimeout(() => {
                                  emotionTagInputRef.current?.blur();
                                }, 0);
                              }}
                            >
                              {s}
                            </div>
                          ))}
                        {emotionTagSuggestions.filter(
                          (s) =>
                            s &&
                            (!form.emotion_tag ||
                              s
                                .toLowerCase()
                                .includes(form.emotion_tag.toLowerCase())) &&
                            s !== form.emotion_tag,
                        ).length === 0 && (
                          <div className="px-3 py-2 text-muted-foreground text-sm bg-card">
                            No suggestions
                          </div>
                        )}
                      </div>
                    )}
                  {formErrors.emotion_tag && (
                    <div className="text-xs text-destructive">
                      {formErrors.emotion_tag}
                    </div>
                  )}
                </div>
                <div className="col-span-2">
                  <label className="block text-sm font-medium mb-1">
                    Screenshot URL
                  </label>
                  <input
                    type="text"
                    value={form.screenshot_url}
                    maxLength={500}
                    onChange={(e) =>
                      setForm({ ...form, screenshot_url: e.target.value })
                    }
                    className="w-full rounded-lg border border-input px-3 py-2 text-sm bg-card text-foreground"
                  />
                  {formErrors.screenshot_url && (
                    <div className="text-xs text-destructive">
                      {formErrors.screenshot_url}
                    </div>
                  )}
                </div>
                <div className="col-span-2">
                  <label className="block text-sm font-medium mb-1">
                    Notes
                  </label>
                  <textarea
                    value={form.notes}
                    onChange={(e) =>
                      setForm({ ...form, notes: e.target.value })
                    }
                    className="w-full rounded-lg border border-input px-3 py-2 text-sm bg-card text-foreground"
                    rows={2}
                  />
                </div>
              </div>
              {formError && (
                <div className="text-destructive text-sm">{formError}</div>
              )}
              <div className="flex justify-end gap-3 mt-4">
                <button
                  type="button"
                  onClick={() => {
                    setShowAddModal(false);
                    setShowStrategyDropdown(false);
                    setShowSetupTypeDropdown(false);
                    setShowEmotionTagDropdown(false);
                    setFormErrors({});
                    setFormError("");
                    setFormSuccess("");
                    setShowTimeframeDropdown(false);
                  }}
                  className="px-4 py-2 text-sm rounded-lg border border-input hover:bg-muted"
                  disabled={formLoading}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 text-sm rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50"
                  disabled={formLoading}
                >
                  {formLoading ? "Saving..." : "Save Trade"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default TradesPage;
