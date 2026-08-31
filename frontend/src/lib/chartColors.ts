import { useTheme } from './theme'

// Chart marks need concrete colors. Only the gridline shade really differs
// between themes; the series colors are the design-system tokens.
const SHARED = {
  revenue: '#14b8a6', // accent
  commission: '#f59e0b', // warning
  units: '#8b5cf6', // violet
  profit: '#22c55e', // positive
  axis: '#64748b', // content-secondary
}

export function useChartColors() {
  const { theme } = useTheme()
  return {
    ...SHARED,
    grid: theme === 'dark' ? '#1f2a3d' : '#e2e8f0',
    tooltipBg: theme === 'dark' ? '#1e293b' : '#ffffff',
    tooltipBorder: theme === 'dark' ? '#1f2a3d' : '#e2e8f0',
    tooltipText: theme === 'dark' ? '#f8fafc' : '#0f172a',
  }
}

export type ChartColors = ReturnType<typeof useChartColors>
