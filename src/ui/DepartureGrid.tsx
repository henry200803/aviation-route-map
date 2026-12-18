import { useMemo, useState } from 'react'
import { CalendarClock, ChevronRight } from 'lucide-react'
import type { Row } from '../domain/metrics'
import { Modal, num, useAtlas, weekdays, AirlineMark } from './common'

export function DepartureGrid({ rows }: { rows: Row[] }) {
  const { t, lang, carriers } = useAtlas()
  const [opened, show] = useState(false)
  const [day, onDay] = useState(0)
  const [hour, onHour] = useState<number>()
  const data = useMemo(() => {
    const slots: Array<Row[][]> = Array.from({ length: 7 }, () => Array.from({ length: 24 }, () => []))
    const totals = Array(7).fill(0) as number[]
    let timed = 0,
      all = 0
    const active = new Set<number>()
    for (const row of rows) {
      const f = row.flight
      for (const d of f.days) {
        totals[Number(d) - 1]++
        all++
        if (!f.departs) continue
        const h = Number(f.departs.slice(0, 2))
        active.add(h)
        slots[Number(d) - 1][h].push(row)
        timed++
      }
    }
    const hours = [...active].sort((a, b) => a - b)
    const peak = Math.max(1, ...slots.flat().map((x) => x.length))
    return { totals, slots, hours, peak, timed, all }
  }, [rows])
  if (!data.timed) return null
  const names =
    lang === 'zh'
      ? weekdays('zh').map((v) => '周' + v)
      : ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
  const flights = (hour == null ? data.slots[day].flat() : data.slots[day][hour].slice()).sort((a, b) =>
    a.flight.departs!.localeCompare(b.flight.departs!),
  )
  const hourLabel = (h: number) => String(h).padStart(2, '0') + ':00'
  const close = () => show(false)
  const choose = (d: number, h?: number) => {
    onDay(d)
    onHour(h === hour && d === day ? undefined : h)
  }
  const title = t('每日起飞时刻表', 'Daily departures')
  return (
    <>
      <button
        className="schedule-link"
        onClick={() => {
          onDay(
            Math.max(
              0,
              data.slots.findIndex((hours) => hours.some((cell) => cell.length)),
            ),
          )
          onHour(undefined)
          show(true)
        }}
      >
        <CalendarClock size={16} />
        <span>{title}</span>
        <span className="mini-days">
          {data.totals.map((n, i) => (
            <i key={i} style={{ height: Math.max(2, (n * 17) / Math.max(1, ...data.totals)) }} />
          ))}
        </span>
        <ChevronRight size={14} />
      </button>
      {opened && (
        <Modal title={title} className="departure-modal" onClose={close}>
          <div className="modal-body">
            <p className="note">
              {t(
                '按出发地当地时间。点击星期查看全天，点击格子查看该小时的班次。',
                'Local departure times. Select a day for its timetable or a cell for a single hour.',
              )}
            </p>
            {data.timed < data.all && (
              <p className="note caution">
                {t('已计入有时刻的 ', 'Timed flights ')}
                {num(data.timed)} / {num(data.all)}
                {t(' 班。星期总量含无时刻班次。', ' · day totals also include untimed flights.')}
              </p>
            )}
            <div className="schedule-grid">
              <div className="schedule-table">
                <span className="grid-label">
                  {t('周计', 'Total')}
                  <b>{num(data.all)}</b>
                </span>
                {data.totals.map((n, d) => (
                  <button
                    className="day-head"
                    key={d}
                    aria-pressed={d === day}
                    onClick={() => choose(d)}
                  >
                    {names[d]}
                    <b>{num(n)}</b>
                  </button>
                ))}
                {data.hours.map((h) => (
                  <div className="schedule-line" key={h}>
                    <div className="grid-label">{hourLabel(h)}</div>
                    {data.slots.map((v, d) => {
                      const n = v[h].length,
                        selected = d === day && hour === h
                      return (
                        <button
                          key={d}
                          disabled={!n}
                          className={'heat-cell' + (selected ? ' picked' : '')}
                          style={{
                            backgroundColor: `rgba(68,209,206,${n ? 0.13 + (0.62 * n) / data.peak : 0.04})`,
                          }}
                          onClick={() => choose(d, h)}
                          aria-label={names[d] + ' ' + hourLabel(h) + ' · ' + n}
                        >
                          {n || '·'}
                        </button>
                      )
                    })}
                  </div>
                ))}
              </div>
              <section className="schedule-items">
                <div className="section-title">
                  <h3>
                    {names[day]}{' '}
                    {hour == null
                      ? t('全天', 'All day')
                      : hourLabel(hour) + ' – ' + hourLabel(hour + 1)}{' '}
                    · {num(flights.length)} {t('班', 'flights')}
                  </h3>
                  {hour != null && (
                    <button className="text-button" onClick={() => onHour(undefined)}>
                      {t('查看全天', 'All day')}
                    </button>
                  )}
                </div>
                <div className="grid-list">
                  {flights.map(({ flight: f, leg }, i) => (
                    <div className="grid-flight" key={i}>
                      <b>{f.departs}</b>
                      <AirlineMark item={carriers.get(f.airline)} code={f.airline} />
                      <div>
                        <strong>{f.number}</strong>
                        <small>
                          {[leg.from.iata, ...(f.via ?? []), leg.to.iata].join(' → ')}
                          {f.support
                            ? ' · ' + t('推算', 'Est.')
                            : f.historySource
                              ? ' · ' + t('历史', 'Past')
                              : ''}
                        </small>
                      </div>
                      <span className="mono">{f.type || '—'}</span>
                    </div>
                  ))}
                  {!flights.length && (
                    <p className="note">
                      {t('这一天没有可用的计划时刻。', 'No scheduled times for this day.')}
                    </p>
                  )}
                </div>
              </section>
            </div>
          </div>
        </Modal>
      )}
    </>
  )
}
