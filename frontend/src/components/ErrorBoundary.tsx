import { Component } from 'react'
import type { ErrorInfo, ReactNode } from 'react'
import { Button, ErrorNote } from './ui'

interface Props {
  children: ReactNode
}
interface State {
  error: Error | null
}

/** Catches render-time crashes so one broken page doesn't blank the whole app. */
export class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null }

  static getDerivedStateFromError(error: Error): State {
    return { error }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('Render error:', error, info.componentStack)
  }

  render() {
    if (this.state.error) {
      return (
        <div className="space-y-4">
          <h1 className="text-xl font-semibold">Something went wrong on this page</h1>
          <ErrorNote message={this.state.error.message} />
          <Button onClick={() => this.setState({ error: null })}>Try again</Button>
        </div>
      )
    }
    return this.props.children
  }
}
