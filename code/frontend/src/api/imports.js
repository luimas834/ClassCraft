// Sending a spreadsheet to the server to be checked, and then to be saved.
//
// The same file goes up twice: once as a dry run for the preview, and once
// for real. Keeping the File object in the wizard's memory is what lets the
// second request be exactly the same as the first.

import { useMutation, useQueryClient } from '@tanstack/react-query'

import { api } from './client.js'

export const TEMPLATE_ADDRESS = '/api/v1/import/template.xlsx'

function asForm(file, dryRun, entity) {
  const form = new FormData()
  form.append('file', file)
  form.append('dry_run', dryRun ? 'true' : 'false')
  if (entity) {
    form.append('entity', entity)
  }
  return form
}

export function useImportFile() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ file, dryRun, source, entity }) =>
      api.upload(
        source === 'csv' ? '/import/csv' : '/import/excel',
        asForm(file, dryRun, source === 'csv' ? entity : null),
      ),
    onSuccess: (report) => {
      // A dry run changed nothing, so nothing needs reloading.
      if (report.saved) {
        queryClient.invalidateQueries()
      }
    },
  })
}
