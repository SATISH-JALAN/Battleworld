type Kid = Node | string | null | undefined | false;
type Props = Record<string, string | number | boolean | EventListener | undefined>;

/** Makes an element. Text always goes in as text, never as markup. */
export function h<K extends keyof HTMLElementTagNameMap>(tag: K, props: Props = {}, ...kids: Kid[]): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (typeof v === 'function') e.addEventListener(k, v);
    else if (v === true) e.setAttribute(k, '');
    else if (v !== false && v !== undefined) e.setAttribute(k, String(v));
  }
  e.append(...kids.filter((x): x is Node | string => !!x));
  return e;
}
export const show = (e: HTMLElement, on: boolean): void => { e.hidden = !on; };
/** A modal panel with a title and a close button. Escape and the browser's own focus handling come free. */
export function panel(cls: string, title: string, ...kids: Kid[]): HTMLDialogElement {
  const d = h('dialog', { class: `panel ${cls}`, 'aria-label': title }, h('div', { class: 'bar' }, h('h2', {}, title), h('button', { class: 'x', 'aria-label': `Close ${title}`, click: () => d.close() }, '\u00d7')), h('div', { class: 'body' }, ...kids));
  d.addEventListener('click', (e) => { if (e.target === d) d.close(); });
  return d;
}
