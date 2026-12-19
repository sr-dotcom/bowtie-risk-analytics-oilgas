'use client'

import React from 'react'

interface SimpleMarkdownProps {
  content?: string | null
  className?: string
}

/**
 * Lightweight markdown renderer, without an external library. Handles 5 constructs:
 * 1. "# ", "## ", "### " → <h2>, <h3>, <h4>
 * 2. "---" → <hr>
 * 3. Lines starting with "- " or "* " → <ul><li>
 * 4. Any other text → <p>
 * 5. **text** → <strong> inline
 *
 * Blank lines separate blocks. A heading, a "---" and a line that starts with a bold label
 * ("**Role:** ...") are always blocks of their own, also without blank lines around them.
 * Any other single \n in a paragraph is treated as a space (not <br>).
 */

function renderInline(text: string): React.ReactNode[] {
  // Replace single newlines with spaces first
  const normalized = text.replace(/\n/g, ' ')
  // Split on **bold** markers
  const parts = normalized.split(/\*\*(.*?)\*\*/g)
  return parts.map((part, idx) =>
    idx % 2 === 1
      ? <strong key={idx}>{part}</strong>
      : part,
  )
}

function isListBlock(lines: string[]): boolean {
  const nonEmpty = lines.filter((l) => l.trim() !== '')
  if (nonEmpty.length === 0) return false
  return nonEmpty.every((l) => /^[-*] /.test(l))
}

function renderBlock(block: string, blockIdx: number): React.ReactElement | null {
  const lines = block.split('\n')

  // Headings: ### → <h4>, ## → <h3>, # → <h2> (most-specific first)
  const firstLine = lines[0].trimEnd()
  if (/^### /.test(firstLine)) {
    return <h4 key={blockIdx} className="mt-3 font-semibold">{firstLine.replace(/^### /, '')}</h4>
  }
  if (/^## /.test(firstLine)) {
    return <h3 key={blockIdx} className="mt-4 font-semibold">{firstLine.replace(/^## /, '')}</h3>
  }
  if (/^# /.test(firstLine)) {
    return <h2 key={blockIdx}>{firstLine.replace(/^# /, '')}</h2>
  }
  // Horizontal rule
  if (/^---\s*$/.test(firstLine)) {
    return <hr key={blockIdx} className="my-3 border-t border-[#2A3442]" />
  }

  if (isListBlock(lines)) {
    const items = lines
      .filter((l) => l.trim() !== '')
      .map((l) => l.replace(/^[-*] /, ''))
    return (
      <ul key={blockIdx} className="list-disc pl-5">
        {items.map((item, i) => (
          <li key={i}>{renderInline(item)}</li>
        ))}
      </ul>
    )
  }
  // Paragraph: join lines with a space
  const joined = lines.join(' ').trim()
  if (joined === '') return null
  return <p key={blockIdx}>{renderInline(joined)}</p>
}

export default function SimpleMarkdown({ content, className }: SimpleMarkdownProps): React.ReactElement | null {
  if (content === undefined || content === null || content === '') {
    return null
  }

  // Put blank lines around every heading, every "---" and every line that starts with a bold label
  const blocks = content
    .replace(/^(?:#{1,3} .*|---[ \t]*|\*\*[^*\n]+:\*\*.*)$/gm, '\n\n$&\n\n')
    .split(/\n\n+/)
  const rendered = blocks
    .map((block, idx) => renderBlock(block, idx))
    .filter((el): el is React.ReactElement => el !== null)

  if (rendered.length === 0) return null

  return <div className={className}>{rendered}</div>
}
