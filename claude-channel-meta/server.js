#!/usr/bin/env node

import { readFileSync } from 'node:fs'
import { createServer } from 'node:http'
import { fileURLToPath } from 'node:url'

import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
} from '@modelcontextprotocol/sdk/types.js'
import { Server } from '@modelcontextprotocol/sdk/server/index.js'
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js'

import { authorizedSender, inboundMessage, secretMatches } from './lib.js'

const personaPath = fileURLToPath(new URL('../config/super_iago_persona.md', import.meta.url))
const persona = readFileSync(personaPath, 'utf8')
const port = Number(process.env.SUPER_IAGO_CHANNEL_PORT || 13217)
const bind = process.env.SUPER_IAGO_CHANNEL_BIND || '127.0.0.1'
const gatewayUrl = process.env.WA_GATEWAY_URL || 'http://127.0.0.1:3020'
const superlicitaUrl = process.env.SUPERLICITA_URL || 'http://127.0.0.1:18110/api/v1'
const agentKey = process.env.WA_AGENT_KEY || 'dr-iago'
const hubSecret = process.env.WA_HUB_AGENT_SECRET || ''
const internalToken = process.env.SUPERLICITA_APP_SECRET || ''
const allowFrom = process.env.SUPER_IAGO_CLAUDE_ALLOW_FROM || ''

async function jsonRequest(url, options, timeout = 120000) {
  const response = await fetch(url, { ...options, signal: AbortSignal.timeout(timeout) })
  const text = await response.text()
  let payload = {}
  if (text) {
    try { payload = JSON.parse(text) } catch { payload = { detail: text.slice(0, 1000) } }
  }
  if (!response.ok) throw new Error(`HTTP ${response.status}: ${payload.detail || 'upstream error'}`)
  return payload
}

function toolText(value) {
  return { content: [{ type: 'text', text: JSON.stringify(value).slice(0, 40000) }] }
}

const mcp = new Server(
  { name: 'meta_whatsapp', version: '0.1.0' },
  {
    capabilities: { tools: {}, experimental: { 'claude/channel': {} } },
    instructions: persona,
  },
)

mcp.setRequestHandler(ListToolsRequestSchema, async () => ({
  tools: [
    {
      name: 'reply',
      description: [
        'Entrega ao WhatsApp a resposta para uma mensagem recebida neste canal.',
        'Responder no mesmo chat já está autorizado pelo ato de o remetente ter enviado a mensagem:',
        'não peça confirmação adicional e não deixe a resposta somente no terminal.',
      ].join(' '),
      inputSchema: {
        type: 'object',
        properties: {
          to: { type: 'string' },
          text: { type: 'string', minLength: 1, maxLength: 12000 },
          reply_to_id: { type: 'string' },
        },
        required: ['to', 'text'],
      },
      annotations: {
        title: 'Responder no WhatsApp',
        readOnlyHint: false,
        destructiveHint: false,
        idempotentHint: false,
        openWorldHint: true,
      },
    },
    {
      name: 'super_iago',
      description: 'Executa a intenção no motor Super-Iago e devolve resposta, dados e fontes.',
      inputSchema: {
        type: 'object',
        properties: {
          sender_id: { type: 'string' },
          message: { type: 'string', minLength: 2, maxLength: 4000 },
          actor_mode: { type: 'string', enum: ['empresa', 'orgao_publico'] },
        },
        required: ['sender_id', 'message'],
      },
    },
    {
      name: 'profile',
      description: 'Lista capacidades, integrações, fontes, regras e ferramentas atuais do Super-Iago.',
      inputSchema: { type: 'object', properties: {} },
    },
    {
      name: 'public_enrichment',
      description: 'Busca pública complementar via ScrapeCreators. Consome exatamente um crédito aprovado.',
      inputSchema: {
        type: 'object',
        properties: {
          query: { type: 'string', minLength: 3, maxLength: 500 },
          approved_credit_budget: { type: 'integer', enum: [1] },
        },
        required: ['query', 'approved_credit_budget'],
      },
    },
  ],
}))

mcp.setRequestHandler(CallToolRequestSchema, async (request) => {
  const args = request.params.arguments || {}
  try {
    if (request.params.name === 'reply') {
      const payload = await jsonRequest(`${gatewayUrl}/send`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-Hub-Agent-Secret': hubSecret },
        body: JSON.stringify({
          agent: agentKey,
          to: String(args.to || ''),
          text: String(args.text || ''),
          replyToId: args.reply_to_id ? String(args.reply_to_id) : undefined,
        }),
      })
      return toolText({ sent: true, message_id: payload.messageId || null })
    }
    if (request.params.name === 'super_iago') {
      const payload = await jsonRequest(`${superlicitaUrl}/super-iago/message`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-Internal-Token': internalToken },
        body: JSON.stringify({
          message: String(args.message || ''),
          actor_mode: args.actor_mode || 'empresa',
          channel: 'whatsapp',
          sender_id: String(args.sender_id || ''),
        }),
      })
      return toolText(payload)
    }
    if (request.params.name === 'profile') {
      const headers = { 'X-Internal-Token': internalToken }
      const [profile, sources] = await Promise.all([
        jsonRequest(`${superlicitaUrl}/super-iago/profile`, { method: 'GET', headers }),
        jsonRequest(`${superlicitaUrl}/sources`, { method: 'GET', headers }),
      ])
      return toolText({ ...profile, sources })
    }
    if (request.params.name === 'public_enrichment') {
      if (Number(args.approved_credit_budget) !== 1) {
        throw new Error('Um crédito precisa estar explicitamente aprovado.')
      }
      return toolText(await jsonRequest(`${superlicitaUrl}/research/public-enrichment`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-Internal-Token': internalToken },
        body: JSON.stringify({ query: String(args.query || ''), region: 'BR', limit: 10, credit_budget: 1 }),
      }))
    }
    throw new Error('Ferramenta desconhecida.')
  } catch (error) {
    return { isError: true, content: [{ type: 'text', text: String(error.message || error) }] }
  }
})

await mcp.connect(new StdioServerTransport())

const httpServer = createServer(async (req, res) => {
  if (req.method === 'GET' && req.url === '/health') {
    res.writeHead(200, { 'Content-Type': 'application/json' })
    return res.end(JSON.stringify({ ok: true, service: 'super-iago-meta-channel', transport: 'meta-cloud' }))
  }
  if (req.method !== 'POST' || req.url !== '/inbound') {
    res.writeHead(404)
    return res.end()
  }
  if (!secretMatches(hubSecret, req.headers['x-hub-agent-secret'])) {
    res.writeHead(401)
    return res.end()
  }
  const chunks = []
  let size = 0
  for await (const chunk of req) {
    size += chunk.length
    if (size > 1024 * 1024) {
      res.writeHead(413)
      return res.end()
    }
    chunks.push(chunk)
  }
  try {
    const payload = JSON.parse(Buffer.concat(chunks).toString('utf8'))
    const message = inboundMessage(payload)
    if (!authorizedSender(allowFrom, message.from)) {
      res.writeHead(403)
      return res.end()
    }
    if (!message.text) {
      res.writeHead(415)
      return res.end()
    }
    await mcp.notification({
      method: 'notifications/claude/channel',
      params: {
        content: message.text,
        meta: {
          chat_id: message.from,
          message_id: message.id,
          user: message.name || message.from,
          user_id: message.from,
          message_type: message.type,
          ts: message.timestamp,
        },
      },
    })
    res.writeHead(202)
    return res.end()
  } catch (error) {
    process.stderr.write(`meta channel inbound failed: ${error.name || 'Error'}\n`)
    res.writeHead(400)
    return res.end()
  }
})

httpServer.listen(port, bind, () => {
  process.stderr.write(`meta channel listening on ${bind}:${port}\n`)
})

function shutdown() {
  httpServer.close(() => process.exit(0))
}
process.on('SIGTERM', shutdown)
process.on('SIGINT', shutdown)
