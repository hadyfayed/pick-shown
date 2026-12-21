// Ark UI Dialog anatomy (headless, Zag state machine) styled with
// Panda. Direction: pass dir from the locale at the app root — Ark
// reads it for placement/keyboard; Panda _rtl + logical props mirror
// layout. Copy Park UI styled components in only with licence/pin
// recorded (MIT, see README) — never vendor them into the kit.
import { Dialog } from '@ark-ui/react/dialog';
import { Portal } from '@ark-ui/react/portal';
import { css } from '../styled-system/css';
import { button } from '../styled-system/recipes';

export function ConfirmDialog({ dir, title, body, confirm }: {
  dir: 'ltr' | 'rtl';
  title: string;
  body: string;
  confirm: string;
}) {
  return (
    <Dialog.Root>
      <Dialog.Trigger className={button({ variant: 'solid' })}>{confirm}</Dialog.Trigger>
      <Portal>
        <Dialog.Backdrop className={css({ position: 'fixed', inset: '0', background: 'black/50' })} />
        <Dialog.Positioner
          className={css({
            position: 'fixed', inset: '0', display: 'flex',
            alignItems: 'center', justifyContent: 'center', padding: '4',
          })}
        >
          <Dialog.Content
            dir={dir}
            className={css({
              background: 'background', color: 'text', borderRadius: 'lg',
              padding: '6', maxWidth: 'md', width: 'full', textAlign: 'start',
              _dark: { border: '1px solid', borderColor: 'accent' },
            })}
          >
            <Dialog.Title className={css({ fontWeight: 'bold', marginBlockEnd: '2' })}>
              {title}
            </Dialog.Title>
            <Dialog.Description>{body}</Dialog.Description>
            <div className={css({ display: 'flex', gap: '3', marginBlockStart: '5', justifyContent: 'flex-end' })}>
              <Dialog.CloseTrigger className={button({ variant: 'outline' })}>
                Cancel
              </Dialog.CloseTrigger>
              <Dialog.CloseTrigger className={button({ variant: 'solid' })}>
                {confirm}
              </Dialog.CloseTrigger>
            </div>
          </Dialog.Content>
        </Dialog.Positioner>
      </Portal>
    </Dialog.Root>
  );
}
