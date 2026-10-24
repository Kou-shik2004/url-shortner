import {
  CheckIcon,
  CopyIcon,
  TrashIcon,
  WarningCircleIcon,
} from "@phosphor-icons/react"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useState } from "react"

import type { LinkStatsResponse } from "@/client"
import {
  deleteLinkApiV1UrlsShortCodeDeleteMutation,
  listLinksApiV1UrlsGetOptions,
  listLinksApiV1UrlsGetQueryKey,
} from "@/client/@tanstack/react-query.gen"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import { Button } from "@/components/ui/button"
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyTitle,
} from "@/components/ui/empty"
import { Skeleton } from "@/components/ui/skeleton"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip"
import { formatDay, withoutScheme } from "@/lib/format"
import { useCopy } from "@/lib/use-copy"
import { strings } from "@/strings"

const text = strings.dashboard
const COUNT = new Intl.NumberFormat("en-GB")

function copyLabel(copied: boolean, failed: boolean) {
  if (failed) return text.copyFailed
  return copied ? text.copied : text.copy
}

function CopyStateIcon({
  copied,
  failed,
}: {
  copied: boolean
  failed: boolean
}) {
  if (failed) return <WarningCircleIcon aria-hidden="true" />
  return copied ? (
    <CheckIcon aria-hidden="true" />
  ) : (
    <CopyIcon aria-hidden="true" />
  )
}

function LinkRow({
  link,
  onDelete,
}: {
  link: LinkStatsResponse
  onDelete: () => void
}) {
  const { copied, failed, copy } = useCopy()
  const label = copyLabel(copied, failed)
  return (
    <TableRow>
      <TableCell className="font-mono">
        <a
          href={link.short_url}
          target="_blank"
          rel="noopener noreferrer"
          className="text-primary underline-offset-4 hover:underline"
        >
          {withoutScheme(link.short_url)}
        </a>
      </TableCell>
      <TableCell
        className="max-w-xs truncate font-mono"
        title={link.destination_url}
      >
        {link.destination_url}
      </TableCell>
      <TableCell>{formatDay(link.created_at)}</TableCell>
      <TableCell className="text-right tabular-nums">
        {COUNT.format(link.click_count)}
      </TableCell>
      <TableCell>
        <div className="flex justify-end gap-2">
          <Tooltip>
            {/* Stays open after the click, so the word changes to "Copied". */}
            <TooltipTrigger
              closeOnClick={false}
              render={
                <Button
                  variant="outline"
                  size="icon-sm"
                  aria-label={`${label} ${link.short_url}`}
                  onClick={() => copy(link.short_url)}
                />
              }
            >
              <CopyStateIcon copied={copied} failed={failed} />
            </TooltipTrigger>
            <TooltipContent>{label}</TooltipContent>
          </Tooltip>
          <Tooltip>
            <TooltipTrigger
              render={
                <Button
                  variant="outline"
                  size="icon-sm"
                  aria-label={`${text.delete} ${link.short_url}`}
                  onClick={onDelete}
                />
              }
            >
              <TrashIcon aria-hidden="true" />
            </TooltipTrigger>
            <TooltipContent>{text.delete}</TooltipContent>
          </Tooltip>
        </div>
        <span role="status" className="sr-only">
          {copied ? text.copiedAnnouncement : ""}
        </span>
      </TableCell>
    </TableRow>
  )
}

export function LinksList() {
  const queryClient = useQueryClient()
  const list = useQuery(listLinksApiV1UrlsGetOptions())
  // The link the Creator is asked about stays set while the dialog closes, so its text does not
  // go blank during the close animation.
  const [target, setTarget] = useState<LinkStatsResponse | null>(null)
  const [confirming, setConfirming] = useState(false)
  // The server deletes in the background and answers 202, so a refetch soon after can still list
  // a link that was deleted. Codes deleted in this session are left out of what is shown.
  const [removed, setRemoved] = useState<ReadonlySet<string>>(new Set())
  const remove = useMutation({
    ...deleteLinkApiV1UrlsShortCodeDeleteMutation(),
    onSuccess: (_data, variables) =>
      setRemoved((codes) => new Set(codes).add(variables.path.short_code)),
    // Whatever went wrong, show what the server really has.
    onError: () =>
      queryClient.invalidateQueries({
        queryKey: listLinksApiV1UrlsGetQueryKey(),
      }),
  })

  function askToDelete(link: LinkStatsResponse) {
    remove.reset()
    setTarget(link)
    setConfirming(true)
  }

  function confirmDelete() {
    if (!target) return
    remove.mutate({ path: { short_code: target.short_code } })
    setConfirming(false)
  }

  if (list.isPending) {
    return (
      <div role="status" aria-label={text.loading} className="border bg-card">
        <div
          data-skeleton-row="header"
          className="flex items-center gap-6 border-b px-4 py-3"
        >
          <Skeleton className="h-4 w-24" />
          <Skeleton className="h-4 w-32" />
          <Skeleton className="h-4 w-20" />
        </div>
        {[0, 1, 2].map((row) => (
          <div
            key={row}
            data-skeleton-row="body"
            className="flex items-center gap-6 px-4 py-4"
          >
            <Skeleton className="h-4 w-48" />
            <Skeleton className="h-4 w-64" />
            <Skeleton className="h-4 w-24" />
          </div>
        ))}
      </div>
    )
  }
  if (list.isError) {
    return (
      <Alert variant="destructive">
        <WarningCircleIcon />
        <AlertTitle>{text.loadFailed.title}</AlertTitle>
        <AlertDescription>{text.loadFailed.body}</AlertDescription>
        <div className="mt-2">
          <Button variant="outline" size="sm" onClick={() => list.refetch()}>
            {text.loadFailed.retry}
          </Button>
        </div>
      </Alert>
    )
  }
  const links = list.data.filter((link) => !removed.has(link.short_code))
  if (links.length === 0) {
    return (
      <Empty className="border">
        <EmptyHeader>
          <EmptyTitle>{text.empty.title}</EmptyTitle>
          <EmptyDescription>{text.empty.body}</EmptyDescription>
        </EmptyHeader>
      </Empty>
    )
  }
  return (
    <div className="flex flex-col gap-4">
      {remove.isError && (
        <Alert variant="destructive">
          <WarningCircleIcon />
          <AlertDescription>{text.deleteFailed}</AlertDescription>
        </Alert>
      )}
      <TooltipProvider>
        <div className="border bg-card">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>{text.columns.short}</TableHead>
                <TableHead>{text.columns.long}</TableHead>
                <TableHead>{text.columns.created}</TableHead>
                <TableHead className="text-right">
                  {text.columns.clicks}
                </TableHead>
                <TableHead>
                  <span className="sr-only">{text.columns.actions}</span>
                </TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {links.map((link) => (
                <LinkRow
                  key={link.short_code}
                  link={link}
                  onDelete={() => askToDelete(link)}
                />
              ))}
            </TableBody>
          </Table>
        </div>
      </TooltipProvider>
      <AlertDialog open={confirming} onOpenChange={setConfirming}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>{text.deleteConfirm.title}</AlertDialogTitle>
            <AlertDialogDescription>
              {text.deleteConfirm.body(target?.short_code ?? "")}
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>{text.deleteConfirm.cancel}</AlertDialogCancel>
            <AlertDialogAction variant="destructive" onClick={confirmDelete}>
              {text.deleteConfirm.confirm}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
