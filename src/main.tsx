import { createRoot } from 'react-dom/client'
import { loadCatalog, asset } from './data/load'
import App from './App'
import './style.css'
import './ui/details.css'
import './ui/responsive.css'

const root = createRoot(document.getElementById('root')!)
root.render(
  <div className="loading-screen">
    <img src={asset('mark.svg')} alt="" />
    AirAtlas
  </div>,
)
loadCatalog()
  .then((initial) => root.render(<App initial={initial} />))
  .catch((error) => {
    console.error(error)
    root.render(
      <div className="loading-screen error">
        <img src={asset('mark.svg')} alt="" />
        <span>地图数据加载失败 / Map data unavailable</span>
        <button className="primary-button" onClick={() => location.reload()}>
          重新加载 · Retry
        </button>
      </div>,
    )
  })
