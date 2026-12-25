import { useEffect, useState } from 'react'
import { Check, Film, LoaderCircle, Play, Sparkles, Upload } from 'lucide-react'
import './App.css'

const API = 'http://localhost:8000'

type Asset = { id: number; filename: string; duration: number | null; width: number | null; height: number | null; frame_rate: number | null; file_size: number }
type Project = { id: string; name: string; instructions: string; status: string; assets: Asset[] }

function App() {
  const [name, setName] = useState('Product launch edit')
  const [instructions, setInstructions] = useState('Remove filler words and long pauses. Add modern subtitles and keep the result concise and engaging.')
  const [files, setFiles] = useState<FileList | null>(null)
  const [project, setProject] = useState<Project | null>(null)
  const [busy, setBusy] = useState(false)
  const [analysis, setAnalysis] = useState<any>(null)
  const [preview, setPreview] = useState<string | null>(null)
  const [quality, setQuality] = useState<any>(null)
  const [error, setError] = useState('')

  useEffect(() => { fetch(`${API}/api/health`).catch(() => setError('Backend is not reachable')) }, [])

  async function createProject() {
    setBusy(true); setError('')
    try {
      const form = new FormData(); form.set('name', name); form.set('instructions', instructions)
      const created = await fetch(`${API}/api/projects`, { method: 'POST', body: form }).then(r => r.json())
      setProject(created)
      if (files?.length) {
        const upload = new FormData(); Array.from(files).forEach(file => upload.append('files', file))
        const result = await fetch(`${API}/api/projects/${created.id}/videos`, { method: 'POST', body: upload }).then(r => r.json())
        setProject({ ...created, assets: result.assets, status: 'uploaded' })
      }
    } catch (e) { setError('Could not create or upload project') }
    finally { setBusy(false) }
  }

  async function runAnalysis() {
    if (!project) return
    setBusy(true); setError('')
    const response = await fetch(`${API}/api/projects/${project.id}/analyse`, { method: 'POST' })
    const data = await response.json(); if (!response.ok) setError(data.detail || 'Analysis failed'); else setAnalysis(data)
    setBusy(false)
  }

  async function approve() {
    if (!project) return
    setBusy(true)
    await fetch(`${API}/api/projects/${project.id}/approve`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ approved: true }) })
    setBusy(false)
  }

  async function render() {
    if (!project) return
    setBusy(true)
    const response = await fetch(`${API}/api/projects/${project.id}/render`, { method: 'POST' })
    const data = await response.json()
    if (response.ok) { setPreview(`${API}${data.preview_url}`); setQuality(data.quality) } else setError(data.detail || 'Render failed')
    setBusy(false)
  }

  const duration = (project?.assets[0]?.duration || 0).toFixed(1)

  return (
    <main>
      <nav><div className="brand"><div className="brand-mark"><Film size={20} /></div><span>ClipMind AI</span></div><div className="status"><span className="status-dot" /> Local workspace</div></nav>
      <div className="shell">
        <aside>
          <p className="eyebrow">New project</p>
          <label>Project name<input value={name} onChange={e => setName(e.target.value)} /></label>
          <label>Editing instructions<textarea value={instructions} onChange={e => setInstructions(e.target.value)} /></label>
          <label className="dropzone"><Upload size={22} /><span><strong>Choose footage</strong><small>MP4, MOV, MKV or WebM</small></span><input type="file" accept="video/*" multiple onChange={e => setFiles(e.target.files)} /></label>
          {files?.length ? <p className="file-count">{files.length} file(s) selected</p> : null}
          <button className="primary" disabled={busy} onClick={createProject}>{busy ? <LoaderCircle className="spin" size={18} /> : <Sparkles size={18} />} Create project</button>
        </aside>

        <section className="workspace">
          {!project ? <div className="empty"><div className="empty-icon"><Film size={32} /></div><h1>Turn footage into a finished story</h1><p>Upload a recording and describe the edit you want.</p></div> :
            <>
              <header><div><p className="eyebrow">Project</p><h1>{project.name}</h1></div><span className="badge">{project.status.replace('_', ' ')}</span></header>
              <div className="asset-card"><div className="asset-icon"><Play size={18} /></div><div><strong>{project.assets[0]?.filename || 'No footage uploaded'}</strong><small>{project.assets[0] ? `${duration}s · ${project.assets[0].width}×${project.assets[0].height} · ${(project.assets[0].file_size / 1048576).toFixed(1)} MB` : 'Waiting for upload'}</small></div></div>
              <div className="steps"><button disabled={!project.assets.length || busy} onClick={runAnalysis}>1 · Analyse</button><button disabled={!analysis || busy} onClick={approve}>2 · Approve edit</button><button disabled={!analysis || busy} onClick={render}>3 · Render</button></div>
              {analysis ? <div className="analysis"><div><p className="eyebrow">AI strategy</p><h2>{analysis.strategy.summary}</h2><ul>{analysis.strategy.steps.map((step: string) => <li key={step}><Check size={15} />{step}</li>)}</ul></div><div className="metrics"><span><strong>{analysis.analysis.fillers.length}</strong>fillers</span><span><strong>{analysis.analysis.pauses.length}</strong>pauses</span><span><strong>{analysis.transcript.words.length}</strong>words</span></div></div> : null}
              {preview ? <div className="preview"><video controls src={preview} /><div className="quality"><strong>Export ready</strong><small>{quality.resolution} · {quality.duration}s · integrity verified</small></div></div> : null}
            </>}
          {error ? <p className="error">{error}</p> : null}
        </section>
      </div>
    </main>
  )
}

export default App
