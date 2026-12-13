/**
 * KAME 1.9.1.0 defect A (owner point 112): the aim grace of the chip's menu inside Agent Zero's "More controls" menu.
 * The page side of `aimingAt` (kame-view.js stays pure: no document there). Installed once by the chip's store.
 */
import { AIM_GRACE_MS, aimingAt } from "/plugins/api_rotation_by_kame/webui/kame-view.js";

/** 1.9.1.0 defect A (owner point 112): while KAME's menu is open inside Agent Zero's "More controls" menu, a mouse
 *  move over another entry of that menu on the way to KAME's panel is kept from that entry (which would open its own
 *  panel and close KAME's). Only inside that menu, only toward the panel, only for AIM_GRACE_MS after the mouse left
 *  KAME's entry. Returns the function that removes the listener. */
export function installAimGrace(isOpen) {
  let exit = null;
  let leftAt = 0;
  const onMove = (event) => {
    const panel = isOpen() ? document.querySelector(".kame-rot-popover.overflow-panel") : null;
    const entry = panel?.id ? document.querySelector(`.overflow-menu [aria-controls="${panel.id}"]`) : null;
    if (!entry) { exit = null; return; }
    const point = [event.clientX, event.clientY];
    if (entry.contains(event.target)) { exit = point; leftAt = 0; return; }
    if (panel.contains(event.target) || !event.target?.closest?.(".overflow-menu")) return;
    if (!exit) return;
    if (!leftAt) leftAt = Date.now();
    if (Date.now() - leftAt <= AIM_GRACE_MS && aimingAt(exit, point, panel.getBoundingClientRect())) {
      event.stopPropagation();
    } else {
      exit = null;
    }
  };
  if (typeof document === "undefined") return () => {};
  document.addEventListener("pointermove", onMove, true);
  return () => document.removeEventListener("pointermove", onMove, true);
}
