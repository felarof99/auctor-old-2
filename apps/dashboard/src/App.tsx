import {
  Activity,
  ArrowDown,
  ArrowUp,
  BarChart3,
  Code2,
  GitCommit,
  GitPullRequest,
  RefreshCw,
  TrendingUp,
  Users,
} from 'lucide-react'
import { useCallback, useEffect, useMemo, useState } from 'react'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Separator } from '@/components/ui/separator'
import { Skeleton } from '@/components/ui/skeleton'
import { cn } from '@/lib/utils'

type DailyEntry = {
  date: string
  commits: number
  merges: number
  insertions: number
  deletions: number
  loc: number
  score: number
}

type Repo = {
  repo: string
  commits: number
  insertions: number
  deletions: number
  loc: number
}

type Engineer = {
  name: string
  commits: number
  merges: number
  insertions: number
  deletions: number
  net_loc: number
  loc: number
  score: number
  active_days: number
  avg_loc_per_day: number
  avg_commits_per_day: number
  repos: Repo[]
  daily: DailyEntry[]
}

type AuctorData = {
  generated_at: string
  ai_scored: boolean
  window: { start: string; end: string; days: number }
  engineers: Engineer[]
  totals: {
    commits: number
    merges: number
    insertions: number
    deletions: number
    net_loc: number
    loc: number
    score: number
  }
}

const CHART_COLORS = [
  '#3b82f6', // blue
  '#ef4444', // red
  '#22c55e', // green
  '#f59e0b', // amber
  '#8b5cf6', // violet
  '#ec4899', // pink
  '#06b6d4', // cyan
  '#f97316', // orange
  '#14b8a6', // teal
  '#6366f1', // indigo
]

function formatDate(iso: string) {
  const d = new Date(`${iso}T00:00:00`)
  return new Intl.DateTimeFormat(undefined, {
    month: 'short',
    day: '2-digit',
  }).format(d)
}

function formatDateTime(iso: string) {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  return new Intl.DateTimeFormat(undefined, {
    month: 'short',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  }).format(d)
}

function StatCard({
  title,
  value,
  sub,
  icon: Icon,
}: {
  title: string
  value: string | number
  sub?: string
  icon: React.ElementType
}) {
  return (
    <Card className="min-w-[140px] flex-1">
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardDescription className="font-medium text-sm">
          {title}
        </CardDescription>
        <Icon className="size-4 text-muted-foreground" />
      </CardHeader>
      <CardContent>
        <div className="font-bold text-2xl">{value}</div>
        {sub ? <p className="text-muted-foreground text-xs">{sub}</p> : null}
      </CardContent>
    </Card>
  )
}

function ScoreBar({
  engineer,
  maxScore,
  color,
  rank,
}: {
  engineer: Engineer
  maxScore: number
  color: string
  rank: number
}) {
  const pct = maxScore > 0 ? (engineer.score / maxScore) * 100 : 0
  return (
    <div className="flex items-center gap-3 py-1.5">
      <span className="w-5 text-right font-mono text-muted-foreground text-xs">
        {rank}
      </span>
      <span className="w-24 truncate font-medium text-sm">{engineer.name}</span>
      <div className="relative h-7 flex-1 overflow-hidden rounded-md bg-secondary">
        <div
          className="absolute inset-y-0 left-0 rounded-md transition-all duration-500"
          style={{ width: `${Math.max(pct, 2)}%`, backgroundColor: color }}
        />
        <span className="absolute inset-y-0 right-2 flex items-center font-mono font-semibold text-foreground text-xs">
          {engineer.score.toFixed(2)}
        </span>
      </div>
      <span className="w-16 text-right font-mono text-muted-foreground text-xs">
        {engineer.commits}c / {engineer.active_days}d
      </span>
    </div>
  )
}

function DailyChart({ engineers }: { engineers: Engineer[] }) {
  const days = engineers[0]?.daily.map((d) => d.date) ?? []

  const maxScore = useMemo(() => {
    let max = 0
    for (const eng of engineers) {
      for (const d of eng.daily) {
        if (d.score > max) max = d.score
      }
    }
    return max || 1
  }, [engineers])

  const W = 800
  const H = 180
  const PAD_L = 40
  const PAD_R = 10
  const PAD_T = 10
  const PAD_B = 30
  const plotW = W - PAD_L - PAD_R
  const plotH = H - PAD_T - PAD_B

  const xStep = days.length > 1 ? plotW / (days.length - 1) : plotW

  function toPath(eng: Engineer) {
    return eng.daily
      .map((d, i) => {
        const x = PAD_L + i * xStep
        const y = PAD_T + plotH - (d.score / maxScore) * plotH
        return `${i === 0 ? 'M' : 'L'}${x},${y}`
      })
      .join(' ')
  }

  const gridLines = [0, 0.25, 0.5, 0.75, 1].map((f) => ({
    y: PAD_T + plotH - f * plotH,
    label: (f * maxScore).toFixed(1),
  }))

  return (
    <div className="flex flex-col gap-1">
      <svg
        viewBox={`0 0 ${W} ${H}`}
        className="w-full"
        preserveAspectRatio="xMidYMid meet"
        role="img"
        aria-label="Daily output score per engineer"
      >
        {gridLines.map((g) => (
          <g key={g.label}>
            <line
              x1={PAD_L}
              y1={g.y}
              x2={W - PAD_R}
              y2={g.y}
              stroke="currentColor"
              strokeOpacity={0.08}
              strokeDasharray="4 4"
            />
            <text
              x={PAD_L - 4}
              y={g.y + 3}
              textAnchor="end"
              fill="currentColor"
              opacity={0.4}
              fontSize={9}
            >
              {g.label}
            </text>
          </g>
        ))}
        {engineers.map((eng, i) => (
          <g key={eng.name}>
            <path
              d={toPath(eng)}
              fill="none"
              stroke={CHART_COLORS[i % CHART_COLORS.length]}
              strokeWidth={2.5}
              strokeLinecap="round"
              strokeLinejoin="round"
            />
            {eng.daily.map((d, j) => (
              <circle
                key={d.date}
                cx={PAD_L + j * xStep}
                cy={PAD_T + plotH - (d.score / maxScore) * plotH}
                r={4}
                fill={CHART_COLORS[i % CHART_COLORS.length]}
                className="hover:r-[6] cursor-pointer opacity-80 hover:opacity-100"
              >
                <title>{`${eng.name}: ${d.score.toFixed(2)} (${formatDate(d.date)})`}</title>
              </circle>
            ))}
          </g>
        ))}
        {days.map((day, i) => (
          <text
            key={day}
            x={PAD_L + i * xStep}
            y={H - 6}
            textAnchor="middle"
            fill="currentColor"
            opacity={0.5}
            fontSize={10}
          >
            {formatDate(day)}
          </text>
        ))}
      </svg>
    </div>
  )
}

function EngineerTable({ engineers }: { engineers: Engineer[] }) {
  const [sortKey, setSortKey] = useState<'score' | 'commits' | 'loc'>('score')
  const sorted = useMemo(
    () => [...engineers].sort((a, b) => b[sortKey] - a[sortKey]),
    [engineers, sortKey],
  )

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b text-muted-foreground">
            <th className="px-3 py-2 text-left font-medium">#</th>
            <th className="px-3 py-2 text-left font-medium">Engineer</th>
            <th
              className={cn(
                'cursor-pointer px-3 py-2 text-right font-medium hover:text-foreground',
                sortKey === 'score' && 'text-foreground',
              )}
              onClick={() => setSortKey('score')}
            >
              Score
            </th>
            <th
              className={cn(
                'cursor-pointer px-3 py-2 text-right font-medium hover:text-foreground',
                sortKey === 'commits' && 'text-foreground',
              )}
              onClick={() => setSortKey('commits')}
            >
              Commits
            </th>
            <th className="px-3 py-2 text-right font-medium">PRs</th>
            <th
              className={cn(
                'cursor-pointer px-3 py-2 text-right font-medium hover:text-foreground',
                sortKey === 'loc' && 'text-foreground',
              )}
              onClick={() => setSortKey('loc')}
            >
              LOC
            </th>
            <th className="px-3 py-2 text-right font-medium">+/-</th>
            <th className="px-3 py-2 text-right font-medium">Active</th>
            <th className="px-3 py-2 text-right font-medium">Avg LOC/d</th>
            <th className="px-3 py-2 text-left font-medium">Repos</th>
          </tr>
        </thead>
        <tbody>
          {sorted.map((eng, i) => (
            <tr
              key={eng.name}
              className="border-b last:border-0 hover:bg-muted/50"
            >
              <td className="px-3 py-2.5 font-mono text-muted-foreground">
                {i + 1}
              </td>
              <td className="px-3 py-2.5 font-semibold">{eng.name}</td>
              <td className="px-3 py-2.5 text-right font-mono font-semibold">
                {eng.score.toFixed(2)}
              </td>
              <td className="px-3 py-2.5 text-right font-mono">
                {eng.commits}
              </td>
              <td className="px-3 py-2.5 text-right font-mono">{eng.merges}</td>
              <td className="px-3 py-2.5 text-right font-mono">
                {eng.loc.toLocaleString()}
              </td>
              <td className="px-3 py-2.5 text-right font-mono">
                <span
                  className={
                    eng.net_loc >= 0 ? 'text-green-600' : 'text-red-500'
                  }
                >
                  {eng.net_loc >= 0 ? (
                    <ArrowUp className="inline size-3" />
                  ) : (
                    <ArrowDown className="inline size-3" />
                  )}
                  {Math.abs(eng.net_loc).toLocaleString()}
                </span>
              </td>
              <td className="px-3 py-2.5 text-right font-mono">
                {eng.active_days}d
              </td>
              <td className="px-3 py-2.5 text-right font-mono">
                {eng.avg_loc_per_day.toFixed(0)}
              </td>
              <td className="px-3 py-2.5">
                <div className="flex flex-wrap gap-1">
                  {eng.repos.map((r) => (
                    <Badge key={r.repo} variant="secondary" className="text-xs">
                      {r.repo}
                    </Badge>
                  ))}
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function Legend({ engineers }: { engineers: Engineer[] }) {
  return (
    <div className="flex flex-wrap gap-3">
      {engineers.map((eng, i) => (
        <div key={eng.name} className="flex items-center gap-1.5 text-xs">
          <div
            className="size-2.5 rounded-full"
            style={{
              backgroundColor: CHART_COLORS[i % CHART_COLORS.length],
            }}
          />
          <span>{eng.name}</span>
        </div>
      ))}
    </div>
  )
}

type BenchmarkEntry = { name: string; data: AuctorData }

function BenchmarkSection({
  team,
  benchmarks,
}: {
  team: AuctorData
  benchmarks: BenchmarkEntry[]
}) {
  const [activeIdx, setActiveIdx] = useState(0)
  const bench = benchmarks[activeIdx]
  if (!bench) return null

  const teamAvg =
    team.engineers.length > 0 ? team.totals.score / team.engineers.length : 0
  const benchAvg =
    bench.data.engineers.length > 0
      ? bench.data.totals.score / bench.data.engineers.length
      : 0
  const maxAvg = Math.max(teamAvg, benchAvg, 0.01)
  const top10 = bench.data.engineers
    .slice()
    .sort((a, b) => b.score - a.score)
    .slice(0, 10)

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="flex items-center gap-2">
              <BarChart3 className="size-4" />
              Benchmark Comparison
            </CardTitle>
            <CardDescription>
              Your team vs reference repos ({bench.data.window.days}d window)
            </CardDescription>
          </div>
          <Badge variant="outline" className="text-xs">
            {bench.data.engineers.length} contributors
          </Badge>
        </div>
      </CardHeader>
      <CardContent className="flex flex-col gap-6">
        {/* Tab switcher */}
        {benchmarks.length > 1 ? (
          <div className="flex gap-1 rounded-lg bg-secondary p-1">
            {benchmarks.map((b, i) => (
              <button
                key={b.name}
                type="button"
                onClick={() => setActiveIdx(i)}
                className={cn(
                  'rounded-md px-3 py-1.5 font-medium text-sm transition-colors',
                  i === activeIdx
                    ? 'bg-background text-foreground shadow-sm'
                    : 'text-muted-foreground hover:text-foreground',
                )}
              >
                {b.name}
              </button>
            ))}
          </div>
        ) : null}

        {/* Avg score comparison */}
        <div className="flex flex-col gap-2">
          <p className="font-medium text-sm">Avg score per engineer</p>
          <div className="flex flex-col gap-1.5">
            <div className="flex items-center gap-3">
              <span className="w-24 text-right text-sm">Your team</span>
              <div className="relative h-6 flex-1 overflow-hidden rounded bg-secondary">
                <div
                  className="absolute inset-y-0 left-0 rounded bg-blue-500 transition-all duration-500"
                  style={{ width: `${(teamAvg / maxAvg) * 100}%` }}
                />
                <span className="absolute inset-y-0 right-2 flex items-center font-mono font-semibold text-xs">
                  {teamAvg.toFixed(2)}
                </span>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <span className="w-24 truncate text-right text-sm">
                {bench.name}
              </span>
              <div className="relative h-6 flex-1 overflow-hidden rounded bg-secondary">
                <div
                  className="absolute inset-y-0 left-0 rounded bg-amber-500 transition-all duration-500"
                  style={{ width: `${(benchAvg / maxAvg) * 100}%` }}
                />
                <span className="absolute inset-y-0 right-2 flex items-center font-mono font-semibold text-xs">
                  {benchAvg.toFixed(2)}
                </span>
              </div>
            </div>
          </div>
          {teamAvg > benchAvg ? (
            <p className="text-green-600 text-xs">
              <ArrowUp className="inline size-3" />
              Your team is{' '}
              {benchAvg > 0
                ? `${((teamAvg / benchAvg - 1) * 100).toFixed(0)}%`
                : '---'}{' '}
              above {bench.name}
            </p>
          ) : (
            <p className="text-amber-600 text-xs">
              <ArrowDown className="inline size-3" />
              {bench.name} is{' '}
              {teamAvg > 0
                ? `${((benchAvg / teamAvg - 1) * 100).toFixed(0)}%`
                : '---'}{' '}
              above your team
            </p>
          )}
        </div>

        <Separator />

        {/* Benchmark top 10 */}
        <div className="flex flex-col gap-2">
          <p className="font-medium text-sm">Top 10 — {bench.name}</p>
          <div className="flex flex-col gap-0.5">
            {top10.map((eng, i) => (
              <ScoreBar
                key={eng.name}
                engineer={eng}
                maxScore={top10[0]?.score ?? 1}
                color="#f59e0b"
                rank={i + 1}
              />
            ))}
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

export function App() {
  const [data, setData] = useState<AuctorData | null>(null)
  const [benchmarks, setBenchmarks] = useState<BenchmarkEntry[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const loadData = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const teamRes = await fetch('/data/stats.json')
      if (!teamRes.ok) throw new Error(`Failed to load data: ${teamRes.status}`)
      setData(await teamRes.json())

      const manifestRes = await fetch('/data/benchmarks.json').catch(() => null)
      if (manifestRes?.ok) {
        const manifest: { name: string; file: string }[] =
          await manifestRes.json()
        const entries: BenchmarkEntry[] = []
        for (const entry of manifest) {
          const res = await fetch(`/data/${entry.file}`).catch(() => null)
          if (res?.ok) {
            entries.push({ name: entry.name, data: await res.json() })
          }
        }
        setBenchmarks(entries)
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadData()
  }, [loadData])

  if (loading && !data) {
    return (
      <div className="min-h-dvh bg-background text-foreground">
        <div className="mx-auto max-w-6xl px-6 py-10">
          <div className="flex flex-wrap gap-4">
            {[1, 2, 3, 4].map((i) => (
              <Card key={i} className="min-w-[140px] flex-1">
                <CardHeader>
                  <Skeleton className="h-4 w-20" />
                </CardHeader>
                <CardContent>
                  <Skeleton className="h-8 w-16" />
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </div>
    )
  }

  if (error || !data) {
    return (
      <div className="min-h-dvh bg-background text-foreground">
        <div className="mx-auto max-w-4xl px-6 py-10">
          <Card>
            <CardHeader>
              <CardTitle>auctor Dashboard</CardTitle>
              <CardDescription>{error ?? 'No data available.'}</CardDescription>
            </CardHeader>
            <CardContent className="text-muted-foreground text-sm">
              Generate data with:
              <pre className="mt-2 overflow-auto rounded-md border bg-muted p-3">
                auctor --json -7d -o apps/dashboard/public/data/stats.json
              </pre>
            </CardContent>
          </Card>
        </div>
      </div>
    )
  }

  const maxScore = Math.max(...data.engineers.map((e) => e.score), 0)
  const windowLabel = `${formatDate(data.window.start)} — ${formatDate(data.window.end)}`

  return (
    <div className="min-h-dvh bg-background text-foreground">
      <div className="mx-auto flex max-w-6xl flex-col gap-6 px-6 py-10">
        {/* Header */}
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="flex flex-col gap-1">
            <h1 className="font-semibold text-2xl leading-none tracking-tight">
              auctor
            </h1>
            <p className="text-muted-foreground text-sm">
              Team output &middot; {windowLabel} ({data.window.days}d)
            </p>
          </div>
          <div className="flex items-center gap-2">
            {data.ai_scored ? (
              <Badge variant="outline" className="text-xs">
                AI scored
              </Badge>
            ) : null}
            <Badge variant="secondary" className="text-xs">
              {formatDateTime(data.generated_at)}
            </Badge>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={loadData}
              disabled={loading}
            >
              <RefreshCw
                className={cn('size-3.5', loading && 'animate-spin')}
              />
              Refresh
            </Button>
          </div>
        </div>

        {/* Stat Cards */}
        <div className="flex flex-wrap gap-4">
          <StatCard
            title="Total Score"
            value={data.totals.score.toFixed(2)}
            sub={`${data.window.days}-day window`}
            icon={TrendingUp}
          />
          <StatCard
            title="Commits"
            value={data.totals.commits}
            sub={`${data.totals.merges} PRs merged`}
            icon={GitCommit}
          />
          <StatCard
            title="Lines of Code"
            value={data.totals.loc.toLocaleString()}
            sub={`net ${data.totals.net_loc >= 0 ? '+' : ''}${data.totals.net_loc.toLocaleString()}`}
            icon={Code2}
          />
          <StatCard
            title="Engineers"
            value={data.engineers.length}
            sub={`${data.engineers.filter((e) => e.active_days > 0).length} active`}
            icon={Users}
          />
        </div>

        <Separator />

        {/* Score per engineer — horizontal bars */}
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="flex items-center gap-2">
                  <Activity className="size-4" />
                  Output per engineer
                </CardTitle>
                <CardDescription>
                  Normalized work score (LOC size x complexity)
                </CardDescription>
              </div>
              <Legend engineers={data.engineers} />
            </div>
          </CardHeader>
          <CardContent>
            <div className="flex flex-col gap-0.5">
              {data.engineers
                .slice()
                .sort((a, b) => b.score - a.score)
                .map((eng, i) => (
                  <ScoreBar
                    key={eng.name}
                    engineer={eng}
                    maxScore={maxScore}
                    color={
                      CHART_COLORS[
                        data.engineers.indexOf(eng) % CHART_COLORS.length
                      ]
                    }
                    rank={i + 1}
                  />
                ))}
            </div>
          </CardContent>
        </Card>

        {/* Daily score timeline */}
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="flex items-center gap-2">
                  <GitPullRequest className="size-4" />
                  Daily Output
                </CardTitle>
                <CardDescription>Score per engineer per day</CardDescription>
              </div>
              <Legend engineers={data.engineers} />
            </div>
          </CardHeader>
          <CardContent>
            <DailyChart engineers={data.engineers} />
          </CardContent>
        </Card>

        {/* Leaderboard Table */}
        <Card>
          <CardHeader>
            <CardTitle>Engineer Leaderboard</CardTitle>
            <CardDescription>Click column headers to sort</CardDescription>
          </CardHeader>
          <CardContent>
            <EngineerTable engineers={data.engineers} />
          </CardContent>
        </Card>

        {/* Benchmark Comparison */}
        {benchmarks.length > 0 ? (
          <BenchmarkSection team={data} benchmarks={benchmarks} />
        ) : null}
      </div>
    </div>
  )
}
