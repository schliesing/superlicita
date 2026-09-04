import test from 'node:test'
import assert from 'node:assert/strict'

import { authorizedSender, inboundMessage, secretMatches } from '../lib.js'

test('allowlist normaliza números e falha fechada quando vazia', () => {
  assert.equal(authorizedSender('5521999999999', '+55 (21) 99999-9999'), true)
  assert.equal(authorizedSender('', '5521999999999'), false)
  assert.equal(authorizedSender('5511888888888', '5521999999999'), false)
})

test('segredo usa comparação exata e mensagem remove metadados excedentes', () => {
  assert.equal(secretMatches('segredo-canario', 'segredo-canario'), true)
  assert.equal(secretMatches('segredo-canario', 'segredo-errado'), false)
  const message = inboundMessage({
    message: {
      from: '+55 (21) 99999-9999', name: 'Rafa', id: 'wamid.1', type: 'text',
      timestamp: '1720000000', text: '  buscar pregões  ', raw: { ignored: true },
    },
  })
  assert.deepEqual(message, {
    from: '5521999999999', name: 'Rafa', id: 'wamid.1', type: 'text',
    timestamp: '1720000000', text: 'buscar pregões',
  })
})
