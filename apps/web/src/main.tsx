import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { App } from './App'
import { liveDeps } from './deps'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App deps={liveDeps} />
  </StrictMode>,
)
