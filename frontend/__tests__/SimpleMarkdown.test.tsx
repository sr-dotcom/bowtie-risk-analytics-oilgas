import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import SimpleMarkdown from '@/components/ui/SimpleMarkdown'

describe('SimpleMarkdown', () => {
  it('renders plain text as a single <p> with exact text content', () => {
    render(<SimpleMarkdown content="Hello world" />)
    const p = screen.getByText('Hello world')
    expect(p.tagName).toBe('P')
  })

  it('splits on \\n\\n into two <p> elements', () => {
    // Use template literal so \n is a real newline, matching production API data
    render(<SimpleMarkdown content={`First paragraph\n\nSecond paragraph`} />)
    expect(screen.getByText('First paragraph').tagName).toBe('P')
    expect(screen.getByText('Second paragraph').tagName).toBe('P')
  })

  it('renders **bold** text as <strong> element', () => {
    render(<SimpleMarkdown content="Some **bold** text" />)
    const strong = screen.getByText('bold')
    expect(strong.tagName).toBe('STRONG')
  })

  it('renders "- item" lines as <ul><li> elements', () => {
    render(<SimpleMarkdown content={`- Alpha\n- Beta\n- Gamma`} />)
    expect(screen.getByText('Alpha').tagName).toBe('LI')
    expect(screen.getByText('Beta').tagName).toBe('LI')
    expect(screen.getByText('Gamma').tagName).toBe('LI')
    // Verify list container
    const lis = document.querySelectorAll('li')
    expect(lis).toHaveLength(3)
    expect(lis[0].closest('ul')).toBeTruthy()
  })

  it('renders "* item" lines as <ul><li> elements', () => {
    render(<SimpleMarkdown content={`* One\n* Two`} />)
    expect(screen.getByText('One').tagName).toBe('LI')
    expect(screen.getByText('Two').tagName).toBe('LI')
  })

  it('renders bold text inside bullet list items', () => {
    render(<SimpleMarkdown content={`- Normal item\n- Item with **bold** word`} />)
    const strong = screen.getByText('bold')
    expect(strong.tagName).toBe('STRONG')
    expect(strong.closest('li')).toBeTruthy()
  })

  it('renders nothing for empty string', () => {
    const { container } = render(<SimpleMarkdown content="" />)
    expect(container.firstChild).toBeNull()
  })

  it('renders nothing for undefined content', () => {
    const { container } = render(<SimpleMarkdown content={undefined} />)
    expect(container.firstChild).toBeNull()
  })

  it('renders nothing for null content', () => {
    const { container } = render(<SimpleMarkdown content={null} />)
    expect(container.firstChild).toBeNull()
  })

  it('applies className to the wrapper div', () => {
    const { container } = render(<SimpleMarkdown content="Some text" className="my-class" />)
    const div = container.firstChild as HTMLElement
    expect(div.tagName).toBe('DIV')
    expect(div.classList.contains('my-class')).toBe(true)
  })

  it('treats single \\n within a paragraph as a space (not <br>)', () => {
    render(<SimpleMarkdown content={`Line one\nLine two`} />)
    // Should render as a single <p> with both lines joined by space
    const p = screen.getByText('Line one Line two')
    expect(p.tagName).toBe('P')
  })

  it('renders "### heading" as <h4>', () => {
    render(<SimpleMarkdown content="### Section Title" />)
    const h4 = screen.getByText('Section Title')
    expect(h4.tagName).toBe('H4')
  })

  it('renders "---" as <hr>', () => {
    const { container } = render(<SimpleMarkdown content="---" />)
    const hr = container.querySelector('hr')
    expect(hr).not.toBeNull()
  })

  it('handles mixed paragraphs and bullet lists separated by \\n\\n', () => {
    render(
      <SimpleMarkdown content={`Intro paragraph\n\n- Bullet A\n- Bullet B\n\nClosing paragraph`} />
    )
    expect(screen.getByText('Intro paragraph').tagName).toBe('P')
    expect(screen.getByText('Bullet A').tagName).toBe('LI')
    expect(screen.getByText('Bullet B').tagName).toBe('LI')
    expect(screen.getByText('Closing paragraph').tagName).toBe('P')
  })

  it('shows every line of an evidence text from the API', () => {
    // Same shape as in src/rag/context_builder.py and pair_context_builder.py: no blank line after
    // "### Result", after "---" or before a list, and three line breaks before "## Target Barrier".
    const result = (n: number, name: string) => `### Result ${n} (RRF: 0.0320, Barrier Rank: ${n}, Incident Rank: 1)
**Barrier:** ${name}
**Family:** alarms | Side: prevention | Status: failed
**Evidence:**
- "First quote on ${name}"
- "Second quote on ${name}"

**Parent Incident:** Report on ${name}
**Incident Summary:** Summary of ${name}
**Recommendations:**
- Advice on ${name}
**Performance Influencing Factors (negative):**
- People: situational awareness
`
    const content = `## Conditioning Barrier — Similar Failures

## Similar Barriers

${result(1, 'gauges')}
---
${result(2, 'valves')}

## Target Barrier — Similar Barriers

## Similar Barriers

${result(1, 'sensors')}`
    const { container } = render(<SimpleMarkdown content={content} />)

    // All the text, in the same order, and none of the Markdown signs
    const withoutSpaces = (text: string | null) => text?.replace(/\s/g, '')
    expect(withoutSpaces(container.textContent)).toBe(
      withoutSpaces(content.replace(/^#+ |^- |^---$|\*\*/gm, ''))
    )
    expect(container.querySelectorAll('h4')).toHaveLength(3)
    expect(container.querySelectorAll('hr')).toHaveLength(1)
    const quote = screen.getByText('"Second quote on valves"')
    expect(quote.tagName).toBe('LI')
    expect(quote.parentElement?.children).toHaveLength(2) // both quotes are in one list
    const paragraphs = [...container.querySelectorAll('p')].map((p) => p.textContent)
    expect(paragraphs).toContain('Barrier: valves') // each bold label starts a new paragraph
  })

  it('keeps a line that directly follows a heading or "---"', () => {
    render(<SimpleMarkdown content={`### Title\nFirst line\n\n---\nSecond line`} />)
    expect(screen.getByText('First line').tagName).toBe('P')
    expect(screen.getByText('Second line').tagName).toBe('P')
  })
})
