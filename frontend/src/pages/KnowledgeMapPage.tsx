import '@xyflow/react/dist/style.css'

import {
  Background,
  Controls,
  type Edge,
  MiniMap,
  type Node,
  ReactFlow,
  type ReactFlowInstance,
  useEdgesState,
  useNodesState,
} from '@xyflow/react'
import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import KnowledgeNodeCard from '@/components/knowledge/KnowledgeNodeCard'
import MapToolbar from '@/components/knowledge/MapToolbar'
import { transformToFlow, type LayoutMode } from '@/components/knowledge/flowLayout'
import { formatReviewStatus } from '@/lib/ui-text'
import { useKnowledgeStore } from '@/stores/knowledgeStore'

const nodeTypes = {
  'knowledge-node': KnowledgeNodeCard,
}

export default function KnowledgeMapPage() {
  const navigate = useNavigate()
  const nodes = useKnowledgeStore((state) => state.nodes)
  const edges = useKnowledgeStore((state) => state.edges)
  const reviewQueue = useKnowledgeStore((state) => state.reviewQueue)
  const selectedNodeId = useKnowledgeStore((state) => state.selectedNodeId)
  const error = useKnowledgeStore((state) => state.error)
  const fetchMap = useKnowledgeStore((state) => state.fetchMap)
  const fetchReviewQueue = useKnowledgeStore((state) => state.fetchReviewQueue)
  const setSelectedNode = useKnowledgeStore((state) => state.setSelectedNode)
  const clearSelectedNodeDetail = useKnowledgeStore((state) => state.clearSelectedNodeDetail)

  const [layoutMode, setLayoutMode] = useState<LayoutMode>('auto')
  const [resolvedLayout, setResolvedLayout] = useState<Exclude<LayoutMode, 'auto'> | null>(null)
  const [flowNodes, setFlowNodes, onNodesChange] = useNodesState<Node>([])
  const [flowEdges, setFlowEdges, onEdgesChange] = useEdgesState<Edge>([])
  const [isFullscreen, setIsFullscreen] = useState(false)
  const [reactFlowInstance, setReactFlowInstance] = useState<ReactFlowInstance | null>(null)
  const canvasRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    void fetchMap()
    void fetchReviewQueue()
    clearSelectedNodeDetail()
  }, [clearSelectedNodeDetail, fetchMap, fetchReviewQueue])

  useEffect(() => {
    let active = true

    void transformToFlow(nodes, edges, { layoutMode }).then((result) => {
      if (!active) {
        return
      }

      setFlowNodes(
        result.nodes.map((node) => ({
          ...node,
          data: {
            ...(node.data as object),
            isSelected: node.id === selectedNodeId,
          },
        })),
      )
      setFlowEdges(result.edges)
      setResolvedLayout(result.resolvedLayout)

      window.requestAnimationFrame(() => {
        reactFlowInstance?.fitView({
          padding: 0.18,
          duration: nodes.length > 40 ? 0 : 260,
        })
      })
    })

    return () => {
      active = false
    }
  }, [edges, layoutMode, nodes, reactFlowInstance, setFlowEdges, setFlowNodes])

  useEffect(() => {
    setFlowNodes((currentNodes) =>
      currentNodes.map((node) => ({
        ...node,
        data: {
          ...(node.data as object),
          isSelected: node.id === selectedNodeId,
        },
      })),
    )
  }, [selectedNodeId, setFlowNodes])

  useEffect(() => {
    const handleFullscreenChange = () => {
      setIsFullscreen(document.fullscreenElement === canvasRef.current)
    }

    document.addEventListener('fullscreenchange', handleFullscreenChange)
    return () => {
      document.removeEventListener('fullscreenchange', handleFullscreenChange)
    }
  }, [])

  async function handleToggleFullscreen() {
    if (!canvasRef.current) {
      return
    }

    if (document.fullscreenElement === canvasRef.current) {
      await document.exitFullscreen()
      return
    }

    await canvasRef.current.requestFullscreen()
  }

  const reviewNodeIds = useMemo(
    () => new Set(reviewQueue.map((item) => item.knowledgeNodeId)),
    [reviewQueue],
  )

  return (
    <div className="space-y-4">
      <section ref={canvasRef} className="glass-panel min-h-[760px] rounded-[28px] p-5">
        <MapToolbar
          layoutMode={layoutMode}
          resolvedLayout={resolvedLayout}
          isFullscreen={isFullscreen}
          onLayoutChange={setLayoutMode}
          onResetViewport={() => {
            reactFlowInstance?.fitView({ padding: 0.18, duration: 180 })
          }}
          onToggleFullscreen={() => {
            void handleToggleFullscreen()
          }}
        />

        <div className="mb-4 flex flex-wrap items-center gap-3 px-1">
          <span className="rounded-full bg-white px-3 py-1 text-xs font-medium uppercase tracking-[0.18em] text-slate-600">
            {nodes.length} 个节点
          </span>
          <span className="rounded-full bg-white px-3 py-1 text-xs font-medium uppercase tracking-[0.18em] text-slate-600">
            {edges.length} 条连线
          </span>
          <span className="rounded-full bg-white px-3 py-1 text-xs font-medium uppercase tracking-[0.18em] text-slate-600">
            {reviewQueue.length} 个待复习
          </span>
        </div>

        <div className="mb-4 rounded-3xl border border-sky-100 bg-sky-50 px-4 py-4 text-sm leading-7 text-sky-900">
          点击节点会直接跳到单独详情页。图谱页只保留少量信息，避免在这里渲染完整摘要导致卡顿。
        </div>

        <div className="h-[680px] overflow-hidden rounded-[26px] bg-slate-50">
          {nodes.length === 0 ? (
            <div className="flex h-full items-center justify-center px-6 text-center text-sm leading-7 text-slate-500">
              先完成一次研究。知识图谱会根据研究产出自动生成。
            </div>
          ) : (
            <ReactFlow
              nodes={flowNodes}
              edges={flowEdges}
              nodeTypes={nodeTypes}
              fitView
              onlyRenderVisibleElements
              nodesDraggable={false}
              nodesConnectable={false}
              elementsSelectable={false}
              onInit={setReactFlowInstance}
              onNodesChange={onNodesChange}
              onEdgesChange={onEdgesChange}
              onNodeClick={(_, node) => {
                setSelectedNode(node.id)
                clearSelectedNodeDetail()
                void navigate(`/app/knowledge/${node.id}`)
              }}
            >
              {nodes.length <= 60 ? (
                <MiniMap
                  pannable
                  zoomable
                  nodeColor={(node) => {
                    const data = node.data as { node?: { mastery: number; needsReview: boolean } }
                    if (data.node?.needsReview) {
                      return '#fb7185'
                    }
                    return (data.node?.mastery ?? 0) >= 0.75 ? '#10b981' : '#f59e0b'
                  }}
                />
              ) : null}
              <Controls />
              <Background color="#cbd5e1" gap={18} />
            </ReactFlow>
          )}
        </div>
      </section>

      {error ? (
        <article className="rounded-[24px] border border-rose-200 bg-rose-50 px-5 py-4 text-sm text-rose-700">
          {error}
        </article>
      ) : null}

      <article className="glass-panel rounded-[28px] p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-xs uppercase tracking-[0.3em] text-slate-500">复习队列</p>
            <h3 className="mt-2 text-xl font-semibold text-slate-950">低于阈值的节点</h3>
          </div>
          <span className="rounded-full bg-white px-3 py-1 text-xs font-medium text-slate-600">
            {reviewQueue.length}
          </span>
        </div>

        <div className="mt-5 space-y-3">
          {reviewQueue.length === 0 ? (
            <div className="rounded-3xl bg-white/70 px-4 py-5 text-sm text-slate-600">
              当前复习队列为空。
            </div>
          ) : (
            reviewQueue.map((item) => (
              <Link
                key={item.id}
                to={`/app/feynman/${item.knowledgeNodeId}`}
                className={[
                  'block rounded-3xl px-4 py-4 text-sm text-slate-700 transition',
                  reviewNodeIds.has(item.knowledgeNodeId)
                    ? 'border border-rose-200 bg-rose-50 hover:bg-rose-100'
                    : 'bg-white/70 hover:bg-white',
                ].join(' ')}
              >
                <div className="font-semibold text-slate-900">{item.title}</div>
                <div className="mt-1 text-xs uppercase tracking-[0.18em] text-slate-500">
                  {formatReviewStatus(item.status)}
                </div>
              </Link>
            ))
          )}
        </div>
      </article>
    </div>
  )
}
