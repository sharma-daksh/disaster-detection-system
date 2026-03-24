import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export const getLiveTweets  = (count = 18) =>
  api.get(`/tweets/live?count=${count}`).then(r => r.data)

export const analyzeTweet   = (text, multilingual = true) =>
  api.post('/analyze/tweet', { text, multilingual }).then(r => r.data)

export const analyzeImage   = (file) => {
  const fd = new FormData()
  fd.append('file', file)
  return api.post('/analyze/image', fd).then(r => r.data)
}

export const analyzeFakeNews = (text) =>
  api.post('/analyze/fakenews', { text }).then(r => r.data)

export const batchFakeNews   = (tweets) =>
  api.post('/analyze/fakenews/batch', { tweets }).then(r => r.data)

export const getHealth       = () =>
  api.get('/health').then(r => r.data)
