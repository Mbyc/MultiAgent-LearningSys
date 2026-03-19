import dagre from '@dagrejs/dagre'
import { MarkerType, type Edge, type Node } from '@xyflow/react'
import ELK from 'elkjs/lib/elk.bundled.js'

import type { KnowledgeEdge, KnowledgeNode } from '@/stores/knowledgeStore'

export type LayoutMode = 'auto' | 'backend' | 'dagre' | 'elk'

const NODE_WIDTH = 240
const NODE_HEIGHT = 132
const elk = new ELK()

function hasCycle(nodes: KnowledgeNode[], edges: KnowledgeEdge[]) {
  const adjacency = new Map<string, string[]>()
  const visiting = new Set<string>()
  const visited = new Set<string>()

  for (const node of nodes) {
    adjacency.set(node.id, [])
  }

  for (const edge of edges) {
    adjacency.get(edge.source)?.push(edge.target)
  }

  const dfs = (nodeId: string): boolean => {
    if (visiting.has(nodeId)) {
      return true
    }
    if (visited.has(nodeId)) {
      return false
    }

    visiting.add(nodeId)
    for (const nextNodeId of adjacency.get(nodeId) ?? []) {
      if (dfs(nextNodeId)) {
        return true
      }
    }
    visiting.delete(nodeId)
    visited.add(nodeId)
    return false
  }

  return nodes.some((node) => dfs(node.id))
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
    graph.setNode(node.id, { width: NODE_WIDTH, height: NODE_HEIGHT })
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
        x: position.x - NODE_WIDTH / 2,
        y: position.y - NODE_HEIGHT / 2,
      })
    }
  }

  return positions
}

async function buildElkPositions(nodes: KnowledgeNode[], edges: KnowledgeEdge[]) {
  const layout = await elk.layout({
    id: 'root',
    layoutOptions: {
      'elk.algorithm': 'layered',
      'elk.direction': 'RIGHT',
      'elk.layered.spacing.nodeNodeBetweenLayers': '90',
      'elk.spacing.nodeNode': '48',
    },
    children: nodes.map((node) => ({
      id: node.id,
      width: NODE_WIDTH,
      height: NODE_HEIGHT,
    })),
    edges: edges.map((edge) => ({
      id: edge.id,
      sources: [edge.source],
      targets: [edge.target],
    })),
  })

  const positions = new Map<string, { x: number; y: number }>()
  for (const child of layout.children ?? []) {
    positions.set(child.id, {
      x: child.x ?? 0,
      y: child.y ?? 0,
    })
  }

  return positions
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

export async function transformToFlow(
  nodes: KnowledgeNode[],
  edges: KnowledgeEdge[],
  options: {
    layoutMode: LayoutMode
  },
) {
  const resolvedLayout =
    options.layoutMode === 'auto'
      ? nodes.length > 24
        ? 'backend'
        : hasCycle(nodes, edges) || edges.length > Math.max(nodes.length - 1, 1)
        ? 'elk'
        : 'dagre'
      : options.layoutMode

  const positions =
    resolvedLayout === 'backend'
      ? null
      : resolvedLayout === 'dagre'
        ? buildDagrePositions(nodes, edges)
        : await buildElkPositions(nodes, edges)

  return {
    nodes: nodes.map((node): Node => ({
      id: node.id,
      type: 'knowledge-node',
      position: positions?.get(node.id) ?? node.position,
      data: {
        node,
        isSelected: false,
      },
      draggable: true,
    })),
    edges: buildFlowEdges(edges),
    resolvedLayout,
  }
}
