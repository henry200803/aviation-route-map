import { createRoot } from 'react-dom/client'
import { loadCarriers } from '../../src/data/load'
import { AirlineMark } from '../../src/ui/common'
import '../../src/style.css'
import '../../src/ui/details.css'

const carriers = await loadCarriers()
const query = new URLSearchParams(location.search).get('only')
const keys = query
  ? query.toUpperCase().split(',')
  : [
      ...new Set(
        [...carriers.values()].filter((item) => item.logo).map((item) => item.icao || item.iata),
      ),
    ]
createRoot(document.getElementById('badges')!).render(
  keys.map((code) => {
    const item = carriers.get(code)
    return (
      <article key={code}>
        <b>
          {code} · {item?.icao}
        </b>
        <img className="original" src={item?.logo} alt={item?.name} />
        <div className="samples">
          <AirlineMark code={code} item={item} />
          <AirlineMark code={code} item={item} />
        </div>
      </article>
    )
  }),
)
