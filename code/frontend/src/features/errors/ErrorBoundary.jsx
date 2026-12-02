// Catches a mistake in our own React code.
//
// Without this, one broken component empties the whole page and the user sees
// white. With it they see the "Something went wrong" page of SCR-04 and can
// reload. React offers no hook for this, so it has to be a class.

import { Component } from 'react'

import { SomethingWentWrongPage } from './ErrorPages.jsx'

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { crashed: false }
  }

  static getDerivedStateFromError() {
    return { crashed: true }
  }

  componentDidCatch(error) {
    // The console is where we look while developing; the user sees the page.
    console.error('A screen crashed:', error)
  }

  render() {
    if (this.state.crashed) {
      return <SomethingWentWrongPage />
    }
    return this.props.children
  }
}
