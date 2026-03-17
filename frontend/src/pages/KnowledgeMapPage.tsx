import '@xyflow/react/dist/style.css'

import dagre from '@dagrejs/dagre'
import {
  Background,
  Controls,
  MarkerType,
  MiniMap,
  ReactFlow,
  type Edge,
  type Node,
} from '@xyflow/react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import {
  type KnowledgeEdge,
  type KnowledgeNode,
  useKnowledgeStore,
} from '@/stores/knowledgeStore'

type LayoutMode = 'backend' | 'dagre'

function masteryColor(mastery: number, needsReview: boolean) {
  if (needsReview) {
    return {
      background: '#fff1f2',
      borderColor: '#fb7185',
      textColor: '#9f1239',
    }
  }

  if (mastery >= 0.75) {
    return {
      background: '#ecfdf5',
      borderColor: '#34d399',
      textColor: '#065f46',
    }
  }

  return {
    background: '#eff6ff',
    borderColor: '#60a5fa',
    textColor: '#1d4ed8',
  }
}

function buildDagrePositions(nodes: KnowledgeNode[], edges: KnowledgeEdge[]) {
  const graph = new dagre.graphlib.Graph()
  graph.setDefaultEdgeLabel(() => ({}))
  graph.setGraph({
    rankdir: 'LR',
    nodesep: 48,
    ranksep: 92,
  })

  for (const node of nodes) {
    graph.setNode(node.id, { width: 220, height: 120 })
  }

  for (const edge of edges) {
    graph.setEdge(edge.source, edge.target)
  }

  dagre.layout(graph)

  const positions = new Map<string, { x: number; y: number }>()
  for (const node of nodes) {
    const position = graph.node(node.id)
    if (position) {
      positions.set(node.id, {
        x: position.x - 110,
        y: position.y - 60,
      })
    }
  }

  return positions
}

function buildFlowNodes(
  nodes: KnowledgeNode[],
  positions: Map<string, { x: number; y: number }> | null,
  selectedNodeId: string | null,
): Node[] {
  return nodes.map((node) => {
    const palette = masteryColor(node.mastery, node.needsReview)
    const position = positions?.get(node.id) ?? node.position

    return {
      id: node.id,
      position,
      data: {
        label: (
          <div className="space-y-2">
            <div className="flex items-start justify-between gap-2">
              <div className="text-sm font-semibold">{node.title}</div>
              <div className="rounded-full bg-white/70 px-2 py-0.5 text-[10px] uppercase tracking-[0.18em]">
                {node.level}
              </div>
            </div>
            <div className="text-xs opacity-80">Mastery {(node.mastery * 100).toFixed(0)}%</div>
            {node.needsReview ? (
              <div className="text-[11px] font-semibold uppercase tracking-[0.18em]">
                Needs review
              </div>
            ) : null}
          </div>
        ),
      },
      draggable: true,
      style: {
        width: 220,
        minHeight: 120,
        borderRadius: 24,
        border: `2px solid ${palette.borderColor}`,
        background: palette.background,
        color: palette.textColor,
        boxShadow:
          selectedNodeId === node.id
            ? '0 18px 40px rgba(15, 23, 42, 0.18)'
            : '0 10px 24px rgba(148, 163, 184, 0.18)',
        padding: 14,
      },
    }
  })
}

function buildFlowEdges(edges: KnowledgeEdge[]): Edge[] {
  return edges.map((edge) => ({
    id: edge.id,
    source: edge.source,
    target: edge.target,
    animated: edge.edgeType === 'dependency',
    markerEnd: { type: MarkerType.ArrowClosed, color: '#334155' },
    style: { stroke: '#334155', strokeWidth: 1.5 },
  }))
}

export default function KnowledgeMapPage() {
  const nodes = useKnowledgeStore((state) => state.nodes)
  const edges = useKnowledgeStore((state) => state.edges)
  const reviewQueue = useKnowledgeStore((state) => state.reviewQueue)
  const selectedNodeId = useKnowledgeStore((state) => state.selectedNodeId)
  const selectedNodeDetail = useKnowledgeStore((state) => state.selectedNodeDetail)
  const error = useKnowledgeStore((state) => state.error)
  const fetchMap = useKnowledgeStore((state) => state.fetchMap)
  const fetchReviewQueue = useKnowledgeStore((state) => state.fetchReviewQueue)
  const fetchNodeDetail = useKnowledgeStore((state) => state.fetchNodeDetail)
  const setSelectedNode = useKnowledgeStore((state) => state.setSelectedNode)

  const [layoutMode, setLayoutMode] = useState<LayoutMode>('backend')

  useEffect(() => {
    void fetchMap()
    void fetchReviewQueue()
  }, [fetchMap, fetchReviewQueue])

  useEffect(() => {
    if (!selectedNodeId && nodes.length > 0) {
      void fetchNodeDetail(nodes[0].id)
    }
  }, [fetchNodeDetail, nodes, selectedNodeId])

  const dagrePositions = layoutMode === 'dagre' ? buildDagrePositions(nodes, edges) : null
  const flowNodes = buildFlowNodes(nodes, dagrePositions, selectedNodeId)
  const flowEdges = buildFlowEdges(edges)

  return (
    <div className="grid gap-4 xl:grid-cols-[1.2fr_0.8fr]">
      <section className="glass-panel min-h-[760px] rounded-[28px] p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3 px-1">
          <div>
            <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Visual graph</p>
            <h3 className="mt-2 text-xl font-semibold text-slate-950">
              {nodes.length} nodes, {edges.length} edges
            </h3>
          </div>

          <div className="inline-flex rounded-full bg-slate-100 p-1">
            {(['backend', 'dagre'] as const).map((mode) => (
              <button
                key={mode}
                type="button"
                onClick={() => setLayoutMode(mode)}
                className={[
                  'rounded-full px-4 py-2 text-xs font-medium uppercase tracking-[0.22em] transition',
                  layoutMode === mode
                    ? 'bg-slate-950 text-white'
                    : 'text-slate-600 hover:text-slate-900',
                ].join(' ')}
              >
                {mode}
              </button>
            ))}
          </div>
        </div>

        <div className="h-[680px] overflow-hidden rounded-[26px] bg-slate-50">
          {nodes.length === 0 ? (
            <div className="flex h-full items-center justify-center px-6 text-center text-sm leading-7 text-slate-500">
              Run a research session first. The graph is populated from completed research output.
            </div>
          ) : (
            <ReactFlow
              nodes={flowNodes}
              edges={flowEdges}
              fitView
              onNodeClick={(_, node) => {
                setSelectedNode(node.id)
                void fetchNodeDetail(node.id)
              }}
            >
              <MiniMap
                pannable
                zoomable
                nodeColor={(node) => (node.id === selectedNodeId ? '#0f172a' : '#94a3b8')}
              />
              <Controls />
              <Background color="#cbd5e1" gap={18} />
            </ReactFlow>
          )}
        </div>
      </section>

      <section className="space-y-4">
        {error ? (
          <article className="rounded-[24px] border border-rose-200 bg-rose-50 px-5 py-4 text-sm text-rose-700">
            {error}
          </article>
        ) : null}

        <article className="glass-panel rounded-[28px] p-6">
          <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Node detail</p>
          <h3 className="mt-2 text-xl font-semibold text-slate-950">
            {selectedNodeDetail?.node.title ?? 'Select a node'}
          </h3>

          {selectedNodeDetail ? (
            <div className="mt-5 space-y-4">
              <div className="grid gap-3 sm:grid-cols-2">
                {[
                  {
                    label: 'Level',
                    value: selectedNodeDetail.node.level,
                  },
                  {
                    label: 'Mastery',
                    value: `${(selectedNodeDetail.node.mastery * 100).toFixed(0)}%`,
                  },
                  {
                    label: 'Needs review',
                    value: selectedNodeDetail.node.needsReview ? 'Yes' : 'No',
                  },
                  {
                    label: 'Interactions',
                    value: `${selectedNodeDetail.bktState?.interactionCount ?? 0}`,
                  },
                ].map((item) => (
                  <div key={item.label} className="rounded-3xl bg-white/70 px-4 py-4">
                    <div className="text-xs uppercase tracking-[0.22em] text-slate-500">
                      {item.label}
                    </div>
                    <div className="mt-2 text-sm font-semibold text-slate-900">{item.value}</div>
                  </div>
                ))}
              </div>

              <div className="rounded-3xl bg-white/70 px-4 py-4">
                <div className="text-xs uppercase tracking-[0.22em] text-slate-500">
                  Summary
                </div>
                <div className="mt-3 text-sm leading-7 text-slate-700">
                  {selectedNodeDetail.summary ?? 'No summary stored for this node yet.'}
                </div>
              </div>

              <div className="rounded-3xl bg-white/70 px-4 py-4">
                <div className="text-xs uppercase tracking-[0.22em] text-slate-500">
                  BKT parameters
                </div>
                <div className="mt-3 grid gap-3 sm:grid-cols-2">
                  {[
                    ['P(Lt)', selectedNodeDetail.bktState?.pLt],
                    ['P(L0)', selectedNodeDetail.bktState?.pL0],
                    ['P(T)', selectedNodeDetail.bktState?.pT],
                    ['P(G)', selectedNodeDetail.bktState?.pG],
                    ['P(S)', selectedNodeDetail.bktState?.pS],
                  ].map(([label, value]) => (
                    <div key={label} className="rounded-2xl bg-slate-50 px-3 py-3 text-sm">
                      <div className="text-xs uppercase tracking-[0.18em] text-slate-500">
                        {label}
                      </div>
                      <div className="mt-2 font-semibold text-slate-900">
                        {typeof value === 'number' ? value.toFixed(3) : 'n/a'}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <Link
                to={`/app/feynman/${selectedNodeDetail.node.id}`}
                className="inline-flex rounded-full bg-slate-950 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-800"
              >
                Practice this node
              </Link>
            </div>
          ) : (
            <div className="mt-5 rounded-3xl bg-white/70 px-4 py-5 text-sm text-slate-600">
              Select a node to inspect stored summary and current BKT values.
            </div>
          )}
        </article>

        <article className="glass-panel rounded-[28px] p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs uppercase tracking-[0.3em] text-slate-500">Review queue</p>
              <h3 className="mt-2 text-xl font-semibold text-slate-950">Nodes below threshold</h3>
            </div>
            <span className="rounded-full bg-white px-3 py-1 text-xs font-medium text-slate-600">
              {reviewQueue.length}
            </span>
          </div>

          <div className="mt-5 space-y-3">
            {reviewQueue.length === 0 ? (
              <div className="rounded-3xl bg-white/70 px-4 py-5 text-sm text-slate-600">
                The review queue is currently empty.
              </div>
            ) : (
              reviewQueue.map((item) => (
                <Link
                  key={item.id}
                  to={`/app/feynman/${item.knowledgeNodeId}`}
                  className="block rounded-3xl bg-white/70 px-4 py-4 text-sm text-slate-700 transition hover:bg-white"
                >
                  <div className="font-semibold text-slate-900">{item.title}</div>
                  <div className="mt-1 text-xs uppercase tracking-[0.18em] text-slate-500">
                    {item.status}
                  </div>
                </Link>
              ))
            )}
          </div>
        </article>
      </section>
    </div>
  )
}
