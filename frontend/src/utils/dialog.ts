/** Fallback light-dismiss для браузеров без атрибута `closedby="any"`. */
export function handleDialogBackdropClick(
  event: MouseEvent,
  dialog: HTMLDialogElement | null,
): void {
  if (!dialog || 'closedBy' in HTMLDialogElement.prototype) return
  if (event.target !== dialog) return
  const rect = dialog.getBoundingClientRect()
  const inside =
    rect.top <= event.clientY &&
    event.clientY <= rect.top + rect.height &&
    rect.left <= event.clientX &&
    event.clientX <= rect.left + rect.width
  if (!inside) {
    dialog.close()
  }
}
