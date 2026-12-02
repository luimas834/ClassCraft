import { describe, expect, it } from 'vitest'

import { colourValues, courseColour, courseColours, teacherColour } from './colours.js'

describe('course colours', () => {
  it('has the twelve colours of Part 7.1', () => {
    expect(courseColours).toHaveLength(12)
    expect(courseColours[0]).toEqual({ background: '#DBEAFE', border: '#3B82F6' })
  })

  it('gives a course code the same colour every time', () => {
    const first = courseColour({ code: 'CSE 4105', colour: null })
    const second = courseColour({ code: 'CSE 4105', colour: null })

    expect(first).toBe(second)
    expect(first).toBeGreaterThanOrEqual(0)
    expect(first).toBeLessThan(12)
  })

  it('uses the chosen colour when the committee picked one', () => {
    expect(courseColour({ code: 'CSE 4105', colour: 7 })).toBe(7)
  })

  it('counts the character codes and wraps into the palette', () => {
    // "A" is 65, so a one-letter code lands on 65 mod 12 = 5.
    expect(courseColour({ code: 'A', colour: null })).toBe(5)
  })

  it('colours a teacher from their code with the same palette', () => {
    expect(teacherColour('ASH')).toBe(teacherColour('ASH'))
    expect(colourValues(teacherColour('ASH'))).toHaveProperty('background')
  })
})
