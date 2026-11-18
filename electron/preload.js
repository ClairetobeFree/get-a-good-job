const { contextBridge } = require('electron')

const arg = process.argv.find((a) => a.startsWith('--api-port='))
const port = arg ? arg.split('=')[1] : '8765'

contextBridge.exposeInMainWorld('appEnv', { apiBase: `http://127.0.0.1:${port}` })
