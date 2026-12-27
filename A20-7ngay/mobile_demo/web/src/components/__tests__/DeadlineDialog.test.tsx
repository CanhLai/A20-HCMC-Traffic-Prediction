import { beforeAll, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import { DeadlineDialog } from '../DeadlineDialog';

beforeAll(() => {
  // jsdom does not implement native <dialog>.showModal/close.
  HTMLDialogElement.prototype.showModal = function showModal() {
    this.open = true;
  };
  HTMLDialogElement.prototype.close = function close() {
    this.open = false;
  };
});

describe('DeadlineDialog (M1.1.1 manual date preservation regressions)', () => {
  it('preserves manually picked date (29/12) when editing time afterward (17:28) — Codex exact repro', () => {
    const onApply = vi.fn();
    const onClose = vi.fn();
    render(
      <DeadlineDialog
        isOpen
        baseAsOfIso="2026-12-27T17:00:00+07:00"
        currentDeadlineIso={null}
        onClose={onClose}
        onApply={onApply}
        onClear={vi.fn()}
      />,
    );

    const dateInput = screen.getByLabelText('Ngày hẹn') as HTMLInputElement;
    const timeInput = screen.getByLabelText('Giờ hẹn') as HTMLInputElement;

    fireEvent.change(dateInput, { target: { value: '2026-12-29' } });
    fireEvent.change(timeInput, { target: { value: '17:28' } });

    expect(dateInput.value).toBe('2026-12-29');
    fireEvent.click(screen.getByRole('button', { name: 'Áp dụng giờ hẹn' }));
    expect(onApply).toHaveBeenCalledWith('2026-12-29T17:28:00+07:00');
  });

  it('supports reverse order (edit time first, then pick date)', () => {
    const onApply = vi.fn();
    render(
      <DeadlineDialog
        isOpen
        baseAsOfIso="2026-12-27T17:00:00+07:00"
        currentDeadlineIso={null}
        onClose={vi.fn()}
        onApply={onApply}
        onClear={vi.fn()}
      />,
    );

    const dateInput = screen.getByLabelText('Ngày hẹn') as HTMLInputElement;
    const timeInput = screen.getByLabelText('Giờ hẹn') as HTMLInputElement;

    fireEvent.change(timeInput, { target: { value: '17:28' } });
    fireEvent.change(dateInput, { target: { value: '2026-12-29' } });

    expect(dateInput.value).toBe('2026-12-29');
    fireEvent.click(screen.getByRole('button', { name: 'Áp dụng giờ hẹn' }));
    expect(onApply).toHaveBeenCalledWith('2026-12-29T17:28:00+07:00');
  });

  it('preserves saved date when re-opening an existing deadline and changing only time', () => {
    const onApply = vi.fn();
    render(
      <DeadlineDialog
        isOpen
        baseAsOfIso="2026-12-27T17:00:00+07:00"
        currentDeadlineIso="2026-12-29T17:28:00+07:00"
        onClose={vi.fn()}
        onApply={onApply}
        onClear={vi.fn()}
      />,
    );

    const dateInput = screen.getByLabelText('Ngày hẹn') as HTMLInputElement;
    const timeInput = screen.getByLabelText('Giờ hẹn') as HTMLInputElement;

    expect(dateInput.value).toBe('2026-12-29');
    fireEvent.change(timeInput, { target: { value: '18:05' } });
    expect(dateInput.value).toBe('2026-12-29');
    fireEvent.click(screen.getByRole('button', { name: 'Áp dụng giờ hẹn' }));
    expect(onApply).toHaveBeenCalledWith('2026-12-29T18:05:00+07:00');
  });

  it('keeps automatic next-day rollover when no manual date was picked (23:50 -> 00:15)', () => {
    const onApply = vi.fn();
    render(
      <DeadlineDialog
        isOpen
        baseAsOfIso="2026-12-27T23:50:00+07:00"
        currentDeadlineIso={null}
        onClose={vi.fn()}
        onApply={onApply}
        onClear={vi.fn()}
      />,
    );

    const dateInput = screen.getByLabelText('Ngày hẹn') as HTMLInputElement;
    const timeInput = screen.getByLabelText('Giờ hẹn') as HTMLInputElement;

    fireEvent.change(timeInput, { target: { value: '00:15' } });
    expect(dateInput.value).toBe('2026-12-28');
    fireEvent.click(screen.getByRole('button', { name: 'Áp dụng giờ hẹn' }));
    expect(onApply).toHaveBeenCalledWith('2026-12-28T00:15:00+07:00');
  });

  it('auto-rolls cleanly across month-end and year-end when no manual date is set', () => {
    const onApplyMonth = vi.fn();
    const { unmount } = render(
      <DeadlineDialog
        isOpen
        baseAsOfIso="2026-11-30T23:50:00+07:00"
        currentDeadlineIso={null}
        onClose={vi.fn()}
        onApply={onApplyMonth}
        onClear={vi.fn()}
      />,
    );
    fireEvent.change(screen.getByLabelText('Giờ hẹn'), { target: { value: '00:15' } });
    expect((screen.getByLabelText('Ngày hẹn') as HTMLInputElement).value).toBe('2026-12-01');
    fireEvent.click(screen.getByRole('button', { name: 'Áp dụng giờ hẹn' }));
    expect(onApplyMonth).toHaveBeenCalledWith('2026-12-01T00:15:00+07:00');
    unmount();

    const onApplyYear = vi.fn();
    render(
      <DeadlineDialog
        isOpen
        baseAsOfIso="2026-12-31T23:50:00+07:00"
        currentDeadlineIso={null}
        onClose={vi.fn()}
        onApply={onApplyYear}
        onClear={vi.fn()}
      />,
    );
    fireEvent.change(screen.getByLabelText('Giờ hẹn'), { target: { value: '00:15' } });
    expect((screen.getByLabelText('Ngày hẹn') as HTMLInputElement).value).toBe('2027-01-01');
    fireEvent.click(screen.getByRole('button', { name: 'Áp dụng giờ hẹn' }));
    expect(onApplyYear).toHaveBeenCalledWith('2027-01-01T00:15:00+07:00');
  });

  it('clears saved deadline, removes "Không gọi lại API", and deduplicates 17:25 preset', () => {
    const onClear = vi.fn();
    render(
      <DeadlineDialog
        isOpen
        baseAsOfIso="2026-12-27T17:00:00+07:00"
        currentDeadlineIso="2026-12-29T17:28:00+07:00"
        onClose={vi.fn()}
        onApply={vi.fn()}
        onClear={onClear}
      />,
    );

    expect(screen.queryByText(/Không gọi lại API/i)).toBeNull();
    const presets1725 = screen.getAllByRole('button', { name: /17:25/ });
    expect(presets1725).toHaveLength(1);

    fireEvent.click(screen.getByRole('button', { name: 'Xóa giờ hẹn' }));
    expect(onClear).toHaveBeenCalledTimes(1);
  });
});
