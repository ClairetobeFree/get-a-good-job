const { app, BrowserWindow, shell } = require('electron')
const { spawn } = require('child_process')
const net = require('net')
const path = require('path')

let win = null
let backend = null
let apiPort = 0

function freePort() {
  return new Promise((resolve, reject) => {
    const srv = net.createServer()
    srv.listen(0, '127.0.0.1', () => {
      const { port } = srv.address()
      srv.close(() => resolve(port))
    })
    srv.on('error', reject)
  })
}

function startBackend(port) {
  const env = { ...process.env, JOBHELPER_DATA: app.getPath('userData'), PYTHONUTF8: '1' }
  if (app.isPackaged) {
    // 打包后：PyInstaller 产物放在 resources/backend/（见 README「打包」）
    const exe = path.join(process.resourcesPath, 'backend', process.platform === 'win32' ? 'jobhelper-backend.exe' : 'jobhelper-backend')
    backend = spawn(exe, ['--port', String(port)], { env })
  } else {
    const py = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3')
    backend = spawn(py, ['run.py', '--port', String(port)], { cwd: path.join(__dirname, '..', 'backend'), env })
  }
  backend.stdout.on('data', (d) => process.stdout.write(`[backend] ${d}`))
  backend.stderr.on('data', (d) => process.stderr.write(`[backend] ${d}`))
  backend.on('exit', (code) => {
    if (code && !app.isQuitting) console.error('backend exited with', code)
  })
}

async function waitHealthy(port, timeoutMs = 20000) {
  const start = Date.now()
  while (Date.now() - start < timeoutMs) {
    try {
      const r = await fetch(`http://127.0.0.1:${port}/api/health`)
      if (r.ok) return
    } catch {}
    await new Promise((r) => setTimeout(r, 300))
  }
  throw new Error('后端服务启动超时')
}

async function createWindow() {
  win = new BrowserWindow({
    width: 1280,
    height: 820,
    minWidth: 1000,
    minHeight: 640,
    title: '求职小助手',
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      additionalArguments: [`--api-port=${apiPort}`],
      contextIsolation: true,
      nodeIntegration: false,
    },
  })
  // 外部链接（各招聘平台）用系统浏览器打开
  win.webContents.setWindowOpenHandler(({ url }) => {
    shell.openExternal(url)
    return { action: 'deny' }
  })
  if (app.isPackaged) win.loadFile(path.join(__dirname, '..', 'frontend', 'dist', 'index.html'))
  else win.loadURL('http://localhost:5173')
}

app.whenReady().then(async () => {
  try {
    apiPort = await freePort()
    startBackend(apiPort)
    await waitHealthy(apiPort)
    await createWindow()
  } catch (e) {
    console.error(e)
    app.quit()
  }
})

app.on('before-quit', () => {
  app.isQuitting = true
  if (backend) backend.kill()
})
app.on('window-all-closed', () => app.quit())
