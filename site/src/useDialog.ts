import { type RefObject, useLayoutEffect } from 'react'

/** Opens the window over the page, and gives the focus back to what opened it when it goes away. */
export function useDialog(dialog: RefObject<HTMLDialogElement | null>) {
  useLayoutEffect(() => {
    const box = dialog.current!
    const before = document.activeElement
    box.showModal()
    return () => {
      box.close()
      if (before instanceof HTMLElement) before.focus({ preventScroll: true })
    }
  }, [dialog])
}
