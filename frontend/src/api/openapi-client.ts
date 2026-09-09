import { client } from './generated/client.gen'
import { createOpenApiAxios } from './http'

client.setConfig({
  axios: createOpenApiAxios(),
  baseURL: '',
  auth: () => localStorage.getItem('token') || ''
})

export { client }
export * from './generated'
