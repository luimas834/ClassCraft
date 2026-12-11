import { beforeEach, describe, expect, it } from 'vitest'

import { editorActions, getEditorState } from './editorStore.js'

describe('editor store', () => {
  beforeEach(() => editorActions.reset())

  it('stores slot options for the dragged card and revision', () => {
    editorActions.startDrag(12)
    editorActions.setOptions(12, 4, [{ day_id: 1, period_id: 2, state: 'free' }])

    expect(getEditorState()).toMatchObject({
      draggedCardId: 12,
      optionsFor: '12:4',
      options: [{ day_id: 1, period_id: 2, state: 'free' }],
    })
  })

  it('keeps a clash confirmation until it is explicitly closed', () => {
    const drop = { cardId: 12, dayId: 1, periodId: 2 }
    editorActions.askToForce(drop)
    expect(getEditorState().clashDrop).toEqual(drop)
    editorActions.closeForce()
    expect(getEditorState().clashDrop).toBeNull()
  })

  it('tracks save state', () => {
    editorActions.setSaveState('saving')
    expect(getEditorState().saveState).toBe('saving')
  })
})
