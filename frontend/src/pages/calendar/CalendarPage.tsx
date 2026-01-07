import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { ChevronLeft, ChevronRight, Loader2, AlertCircle } from 'lucide-react';
import { api } from '@/services/api';
import { cn, formatCurrency, getPnLColorClass } from '@/lib/utils';
import type { CalendarResponse, CalendarDay } from '@/types';

const DAYS_OF_WEEK = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const MONTHS = [
  'January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December'
];

export function CalendarPage() {
  const today = new Date();
  const [year, setYear] = useState(today.getFullYear());
  const [month, setMonth] = useState(today.getMonth() + 1);

  // Fetch calendar data
  const calendarQuery = useQuery({
    queryKey: ['calendar', year, month],
    queryFn: () => api.get<CalendarResponse>(`/calendar/trades?year=${year}&month=${month}`),
  });

  const goToPreviousMonth = () => {
    if (month === 1) {
      setMonth(12);
      setYear(year - 1);
    } else {
      setMonth(month - 1);
    }
  };

  const goToNextMonth = () => {
    if (month === 12) {
      setMonth(1);
      setYear(year + 1);
    } else {
      setMonth(month + 1);
    }
  };

  const goToToday = () => {
    setYear(today.getFullYear());
    setMonth(today.getMonth() + 1);
  };

  // Generate calendar grid
  const getDaysInMonth = (year: number, month: number) => {
    return new Date(year, month, 0).getDate();
  };

  const getFirstDayOfMonth = (year: number, month: number) => {
    return new Date(year, month - 1, 1).getDay();
  };

  const daysInMonth = getDaysInMonth(year, month);
  const firstDayOfMonth = getFirstDayOfMonth(year, month);
  const daysInPrevMonth = getDaysInMonth(year, month - 1);

  // Create calendar days map from API data
  const tradeDaysMap = new Map<string, CalendarDay>();
  if (calendarQuery.data?.days) {
    calendarQuery.data.days.forEach((day) => {
      tradeDaysMap.set(day.date, day);
    });
  }

  // Generate calendar cells
  const calendarCells = [];

  // Previous month days
  for (let i = firstDayOfMonth - 1; i >= 0; i--) {
    calendarCells.push({
      day: daysInPrevMonth - i,
      isCurrentMonth: false,
      date: null,
    });
  }

  // Current month days
  for (let day = 1; day <= daysInMonth; day++) {
    const dateStr = `${year}-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
    const tradeDay = tradeDaysMap.get(dateStr);
    calendarCells.push({
      day,
      isCurrentMonth: true,
      date: dateStr,
      tradeDay,
    });
  }

  // Next month days (fill remaining cells to complete the grid)
  const remainingCells = 42 - calendarCells.length;
  for (let day = 1; day <= remainingCells; day++) {
    calendarCells.push({
      day,
      isCurrentMonth: false,
      date: null,
    });
  }

  const isLoading = calendarQuery.isLoading;
  const error = calendarQuery.error;
  const calendarData = calendarQuery.data;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold">Trading Calendar</h1>
          <p className="text-muted-foreground">View your trading activity by date</p>
        </div>
      </div>

      {/* Calendar Card */}
      <div className="rounded-xl border bg-card p-6">
        {/* Calendar Navigation */}
        <div className="flex items-center justify-between mb-6">
          <button
            onClick={goToPreviousMonth}
            className="p-2 rounded-lg hover:bg-muted transition-colors"
          >
            <ChevronLeft className="h-5 w-5" />
          </button>

          <div className="flex items-center gap-4">
            <h2 className="text-xl font-semibold">
              {MONTHS[month - 1]} {year}
            </h2>
            <button
              onClick={goToToday}
              className="text-sm text-primary hover:underline"
            >
              Today
            </button>
          </div>

          <button
            onClick={goToNextMonth}
            className="p-2 rounded-lg hover:bg-muted transition-colors"
          >
            <ChevronRight className="h-5 w-5" />
          </button>
        </div>

        {/* Monthly Summary */}
        {calendarData && (
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-6 p-4 rounded-lg bg-muted/50">
            <div>
              <p className="text-sm text-muted-foreground">Monthly P&L</p>
              <p className={cn('text-lg font-semibold number', getPnLColorClass(calendarData.monthly_pnl))}>
                {formatCurrency(calendarData.monthly_pnl)}
              </p>
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Total Trades</p>
              <p className="text-lg font-semibold number">{calendarData.monthly_trades}</p>
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Win Rate</p>
              <p className="text-lg font-semibold number">{parseFloat(calendarData.monthly_win_rate).toFixed(1)}%</p>
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Profitable Days</p>
              <p className="text-lg font-semibold number">
                {calendarData.profitable_days} / {calendarData.profitable_days + calendarData.losing_days}
              </p>
            </div>
          </div>
        )}

        {/* Calendar Grid */}
        {isLoading ? (
          <div className="flex h-96 items-center justify-center">
            <Loader2 className="h-8 w-8 animate-spin text-primary" />
          </div>
        ) : error ? (
          <div className="flex h-96 items-center justify-center">
            <div className="flex flex-col items-center gap-2 text-center">
              <AlertCircle className="h-8 w-8 text-destructive" />
              <p className="text-muted-foreground">Failed to load calendar data</p>
            </div>
          </div>
        ) : (
          <div className="overflow-x-auto">
            {/* Days of week header */}
            <div className="grid grid-cols-7 gap-1 mb-2">
              {DAYS_OF_WEEK.map((day) => (
                <div
                  key={day}
                  className="text-center text-sm font-medium text-muted-foreground py-2"
                >
                  {day}
                </div>
              ))}
            </div>

            {/* Calendar days grid */}
            <div className="grid grid-cols-7 gap-1">
              {calendarCells.map((cell, index) => {
                const isToday =
                  cell.isCurrentMonth &&
                  cell.day === today.getDate() &&
                  month === today.getMonth() + 1 &&
                  year === today.getFullYear();

                const dayResult = cell.tradeDay?.day_result;

                return (
                  <div
                    key={index}
                    className={cn(
                      'calendar-day',
                      !cell.isCurrentMonth && 'opacity-30',
                      isToday && 'ring-2 ring-primary',
                      dayResult === 'PROFIT' && 'calendar-day-profit',
                      dayResult === 'LOSS' && 'calendar-day-loss',
                      dayResult === 'BREAKEVEN' && 'calendar-day-breakeven'
                    )}
                  >
                    <span className={cn('text-sm', isToday && 'font-bold text-primary')}>
                      {cell.day}
                    </span>

                    {cell.tradeDay && cell.tradeDay.trade_count > 0 && (
                      <div className="mt-1 space-y-1">
                        <p className="text-xs font-medium">
                          {cell.tradeDay.trade_count} trade{cell.tradeDay.trade_count !== 1 ? 's' : ''}
                        </p>
                        <p
                          className={cn(
                            'text-xs font-semibold number',
                            getPnLColorClass(cell.tradeDay.total_pnl)
                          )}
                        >
                          {formatCurrency(cell.tradeDay.total_pnl)}
                        </p>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Legend */}
        <div className="flex items-center justify-center gap-6 mt-6 pt-4 border-t border-border">
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded bg-profit/20 border border-profit/30" />
            <span className="text-sm text-muted-foreground">Profit</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded bg-loss/20 border border-loss/30" />
            <span className="text-sm text-muted-foreground">Loss</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded bg-neutral/20 border border-neutral/30" />
            <span className="text-sm text-muted-foreground">Breakeven</span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default CalendarPage;
