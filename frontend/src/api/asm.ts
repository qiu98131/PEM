import {
  addTicketLogApiV1AsmTicketsTicketIdLogsPost,
  client,
  closeTicketApiV1AsmTicketsTicketIdClosePost,
  createAssetFromShippingApiV1AsmAssetsFromShippingShippingIdPost,
  createInstallationApiV1AsmInstallationsPost,
  createTicketApiV1AsmTicketsPost,
  createTicketFromEventApiV1AsmRemoteEventsEventIdCreateTicketPost,
  createTicketVehicleApplyApiV1AsmTicketsTicketIdVehicleApplyPost,
  dispatchTicketApiV1AsmTicketsTicketIdDispatchPost,
  getAsmDashboardApiV1AsmDashboardGet,
  getInstallationApiV1AsmInstallationsInstIdGet,
  getTicketApiV1AsmTicketsTicketIdGet,
  getTicketContextApiV1AsmTicketsTicketIdContextGet,
  importOfflinePackageApiV1AsmRemoteOfflinePackagesImportPost,
  issueDeviceSecretApiV1AsmRemoteAssetsAssetIdSecretPost,
  listEquipmentAssetsApiV1EquipmentsGet,
  listInstallationsApiV1AsmInstallationsGet,
  listRemoteDevicesApiV1AsmRemoteDevicesGet,
  listRemoteEventsApiV1AsmRemoteEventsGet,
  listServiceStaffApiV1AsmServiceStaffGet,
  listShippingsApiV1ErpShippingGet,
  listTicketsApiV1AsmTicketsGet,
  passInstallationApiV1AsmInstallationsInstIdPassPost,
  revokeDeviceSecretApiV1AsmRemoteAssetsAssetIdRevokePost,
  submitInstallationApiV1AsmInstallationsInstIdSubmitPost,
  updateInstallationApiV1AsmInstallationsInstIdPut,
  updateTicketLiabilityApiV1AsmTicketsTicketIdLiabilityPost,
  uploadSiteRetestApiV1AsmTicketsTicketIdRetestPost,
  validateRemoteCommandApiV1AsmRemoteValidateCommandPost,
  type AsmInstallationCreate,
  type AsmInstallationPassRequest,
  type AsmInstallationUpdate,
  type AsmTicketCloseRequest,
  type AsmTicketCreate,
  type AsmTicketDispatchRequest,
  type AsmTicketLiabilityRequest,
  type AsmTicketLogCreate,
  type AsmTicketRetestRequest,
  type AsmTicketVehicleRequest,
  type AssetFromShippingCreate,
  type DeviceSecretIssueRequest,
} from '@/api/openapi-client'

async function unwrap<T = any>(promise: Promise<any>): Promise<T> {
  const res = await promise
  if (res && res.error) {
    throw res.error
  }
  const payload = res?.data
  if (payload && typeof payload === 'object' && 'data' in payload) {
    return payload.data as T
  }
  return payload as T
}

export const asmApi = {
  getDashboard: () =>
    unwrap(getAsmDashboardApiV1AsmDashboardGet({ client, throwOnError: true })),

  listServiceStaff: () =>
    unwrap(listServiceStaffApiV1AsmServiceStaffGet({ client, throwOnError: true })),

  listEquipments: (keyword?: string) =>
    unwrap(
      listEquipmentAssetsApiV1EquipmentsGet({
        client,
        query: keyword ? { keyword } : undefined,
        throwOnError: true,
      })
    ),

  listShippings: (size = 50) =>
    unwrap(
      listShippingsApiV1ErpShippingGet({
        client,
        query: { page: 1, size },
        throwOnError: true,
      })
    ),

  createAssetFromShipping: (shippingId: number, body: AssetFromShippingCreate = {}) =>
    unwrap(
      createAssetFromShippingApiV1AsmAssetsFromShippingShippingIdPost({
        client,
        path: { shipping_id: shippingId },
        body,
        throwOnError: true,
      })
    ),

  listInstallations: (params?: { keyword?: string; status?: string; page?: number; size?: number }) =>
    unwrap(
      listInstallationsApiV1AsmInstallationsGet({
        client,
        query: params,
        throwOnError: true,
      })
    ),

  createInstallation: (body: AsmInstallationCreate) =>
    unwrap(
      createInstallationApiV1AsmInstallationsPost({
        client,
        body,
        throwOnError: true,
      })
    ),

  getInstallation: (instId: number) =>
    unwrap(
      getInstallationApiV1AsmInstallationsInstIdGet({
        client,
        path: { inst_id: instId },
        throwOnError: true,
      })
    ),

  updateInstallation: (instId: number, body: AsmInstallationUpdate) =>
    unwrap(
      updateInstallationApiV1AsmInstallationsInstIdPut({
        client,
        path: { inst_id: instId },
        body,
        throwOnError: true,
      })
    ),

  submitInstallation: (instId: number, approverId?: number) =>
    unwrap(
      submitInstallationApiV1AsmInstallationsInstIdSubmitPost({
        client,
        path: { inst_id: instId },
        query: approverId ? { approver_id: approverId } : undefined,
        throwOnError: true,
      })
    ),

  passInstallation: (instId: number, body: AsmInstallationPassRequest = {}) =>
    unwrap(
      passInstallationApiV1AsmInstallationsInstIdPassPost({
        client,
        path: { inst_id: instId },
        body,
        throwOnError: true,
      })
    ),

  listTickets: (params?: {
    keyword?: string
    status?: string
    fault_category?: string
    page?: number
    size?: number
  }) =>
    unwrap(
      listTicketsApiV1AsmTicketsGet({
        client,
        query: params,
        throwOnError: true,
      })
    ),

  createTicket: (body: AsmTicketCreate) =>
    unwrap(
      createTicketApiV1AsmTicketsPost({
        client,
        body,
        throwOnError: true,
      })
    ),

  getTicket: (ticketId: number) =>
    unwrap(
      getTicketApiV1AsmTicketsTicketIdGet({
        client,
        path: { ticket_id: ticketId },
        throwOnError: true,
      })
    ),

  getTicketContext: (ticketId: number) =>
    unwrap(
      getTicketContextApiV1AsmTicketsTicketIdContextGet({
        client,
        path: { ticket_id: ticketId },
        throwOnError: true,
      })
    ),

  dispatchTicket: (ticketId: number, body: AsmTicketDispatchRequest) =>
    unwrap(
      dispatchTicketApiV1AsmTicketsTicketIdDispatchPost({
        client,
        path: { ticket_id: ticketId },
        body,
        throwOnError: true,
      })
    ),

  addTicketLog: (ticketId: number, body: AsmTicketLogCreate) =>
    unwrap(
      addTicketLogApiV1AsmTicketsTicketIdLogsPost({
        client,
        path: { ticket_id: ticketId },
        body,
        throwOnError: true,
      })
    ),

  uploadSiteRetest: (ticketId: number, body: AsmTicketRetestRequest) =>
    unwrap(
      uploadSiteRetestApiV1AsmTicketsTicketIdRetestPost({
        client,
        path: { ticket_id: ticketId },
        body,
        throwOnError: true,
      })
    ),

  updateTicketLiability: (ticketId: number, body: AsmTicketLiabilityRequest) =>
    unwrap(
      updateTicketLiabilityApiV1AsmTicketsTicketIdLiabilityPost({
        client,
        path: { ticket_id: ticketId },
        body,
        throwOnError: true,
      })
    ),

  createLinkedVehicleApply: (ticketId: number, body: AsmTicketVehicleRequest) =>
    unwrap(
      createTicketVehicleApplyApiV1AsmTicketsTicketIdVehicleApplyPost({
        client,
        path: { ticket_id: ticketId },
        body,
        throwOnError: true,
      })
    ),

  closeTicket: (ticketId: number, body: AsmTicketCloseRequest) =>
    unwrap(
      closeTicketApiV1AsmTicketsTicketIdClosePost({
        client,
        path: { ticket_id: ticketId },
        body,
        throwOnError: true,
      })
    ),

  listRemoteDevices: (params?: { keyword?: string; online_status?: string }) =>
    unwrap(
      listRemoteDevicesApiV1AsmRemoteDevicesGet({
        client,
        query: params,
        throwOnError: true,
      })
    ),

  listRemoteEvents: (params?: {
    asset_id?: number
    ticket_id?: number
    ingest_channel?: string
    severity?: string
    page?: number
    size?: number
  }) =>
    unwrap(
      listRemoteEventsApiV1AsmRemoteEventsGet({
        client,
        query: params,
        throwOnError: true,
      })
    ),

  issueDeviceSecret: (assetId: number, body: DeviceSecretIssueRequest) =>
    unwrap(
      issueDeviceSecretApiV1AsmRemoteAssetsAssetIdSecretPost({
        client,
        path: { asset_id: assetId },
        body,
        throwOnError: true,
      })
    ),

  revokeDeviceSecret: (assetId: number) =>
    unwrap(
      revokeDeviceSecretApiV1AsmRemoteAssetsAssetIdRevokePost({
        client,
        path: { asset_id: assetId },
        throwOnError: true,
      })
    ),

  validateRemoteCommand: (assetId: number, commandCode: string) =>
    unwrap(
      validateRemoteCommandApiV1AsmRemoteValidateCommandPost({
        client,
        body: { asset_id: assetId, command_code: commandCode },
        throwOnError: true,
      })
    ),

  importOfflinePackage: (file: File, params?: { asset_id?: number; ticket_id?: number }) =>
    unwrap(
      importOfflinePackageApiV1AsmRemoteOfflinePackagesImportPost({
        client,
        body: { file },
        query: params,
        throwOnError: true,
      })
    ),

  createTicketFromEvent: (eventId: number) =>
    unwrap(
      createTicketFromEventApiV1AsmRemoteEventsEventIdCreateTicketPost({
        client,
        path: { event_id: eventId },
        throwOnError: true,
      })
    ),
}
