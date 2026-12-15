/** Collapse runs of whitespace and trim, so "  path   params " and "path params" search the same. */
export function normalizeQuery(text: string): string {
  return text.trim().replace(/\s+/g, " ");
}