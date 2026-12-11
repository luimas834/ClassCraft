import { create } from 'zustand'

const initial = {
  draggedCardId: null,
  options: [],
  optionsFor: null,
  saveState: 'idle',
  clashDrop: null,
  problemsOpen: false,
  hoveredSlot: null,
  undoStack: [],
  redoStack: [],
}

export const useEditorStore = create(() => ({ ...initial }))

const setState = (patch) => {
  useEditorStore.setState((state) => ({
    ...state,
    ...(typeof patch === 'function' ? patch(state) : patch),
  }))
}

export const editorActions = {
  startDrag(cardId) {
    setState({ draggedCardId: cardId, options: [], optionsFor: null, clashDrop: null })
  },
  setOptions(cardId, revision, slots) {
    setState({ options: slots ?? [], optionsFor: `${cardId}:${revision}` })
  },
  clearDrag() {
    setState({ draggedCardId: null, clashDrop: null, hoveredSlot: null })
  },
  setSaveState(saveState) {
    setState({ saveState })
  },
  askToForce(drop) {
    setState({ clashDrop: drop })
  },
  hoverSlot(slot) {
    setState({ hoveredSlot: slot })
  },
  clearHover() {
    setState({ hoveredSlot: null })
  },
  closeForce() {
    setState({ clashDrop: null })
  },
  showProblems(problemsOpen = true) {
    setState({ problemsOpen })
  },
  pushHistory(action) {
    if (!action) return
    setState((state) => ({
      undoStack: [...state.undoStack, action].slice(-50),
      redoStack: [],
    }))
  },
  takeUndo() {
    let action = null
    setState((state) => {
      if (!state.undoStack.length) return state
      action = state.undoStack[state.undoStack.length - 1]
      return {
        undoStack: state.undoStack.slice(0, -1),
        redoStack: [...state.redoStack, action],
      }
    })
    return action
  },
  takeRedo() {
    let action = null
    setState((state) => {
      if (!state.redoStack.length) return state
      action = state.redoStack[state.redoStack.length - 1]
      return {
        redoStack: state.redoStack.slice(0, -1),
        undoStack: [...state.undoStack, action],
      }
    })
    return action
  },
  clearHistory() {
    setState({ undoStack: [], redoStack: [] })
  },
  reset() {
    useEditorStore.setState({ ...initial })
  },
}

export function getEditorState() {
  return useEditorStore.getState()
}
