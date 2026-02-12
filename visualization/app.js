// === D3.js Force-Directed Graph Visualization ===

document.addEventListener('DOMContentLoaded', function () {
    'use strict';

    // State management
    let selectedNodeId = null;

    // Color palette for groups (50 distinct colors)
    const colorScale = d3.scaleOrdinal()
        .domain(d3.range(1, 51))
        .range([
            '#ff6b6b', '#4ecdc4', '#45b7d1', '#96ceb4', '#ffeaa7',
            '#dda0dd', '#98d8c8', '#f7dc6f', '#bb8fce', '#85c1e9',
            '#f8b500', '#00cec9', '#fd79a8', '#a29bfe', '#74b9ff',
            '#ff7675', '#00b894', '#e17055', '#6c5ce7', '#fdcb6e',
            '#e84393', '#00b5ad', '#f39c12', '#9b59b6', '#3498db',
            '#1abc9c', '#e74c3c', '#2ecc71', '#f1c40f', '#9c88ff',
            '#ff9ff3', '#54a0ff', '#5f27cd', '#00d2d3', '#ff9f43',
            '#ee5a24', '#0abde3', '#10ac84', '#341f97', '#f368e0',
            '#01a3a4', '#c44569', '#546de5', '#e15f41', '#574b90',
            '#fc5c65', '#26de81', '#fd9644', '#a55eea', '#778beb'
        ]);

    // Get dimensions
    const container = document.querySelector('.graph-container');
    const width = container.clientWidth;
    const height = container.clientHeight;

    // Create SVG
    const svg = d3.select('#graph')
        .attr('width', width)
        .attr('height', height);

    // Add zoom behavior
    const g = svg.append('g');

    const zoom = d3.zoom()
        .scaleExtent([0.1, 4])
        .on('zoom', (event) => {
            g.attr('transform', event.transform);
        });

    svg.call(zoom);

    // Filter edges to only include valid nodes
    const nodeIds = new Set(graphData.nodes.map(n => n.id));
    const validEdges = graphData.edges.filter(e =>
        nodeIds.has(e.source) && nodeIds.has(e.target)
    );

    // Create node lookup
    const nodeById = new Map(graphData.nodes.map(n => [n.id, n]));

    // Create force simulation
    const simulation = d3.forceSimulation(graphData.nodes)
        .force('link', d3.forceLink(validEdges)
            .id(d => d.id)
            .distance(80)
            .strength(0.5))
        .force('charge', d3.forceManyBody()
            .strength(-200)
            .distanceMax(400))
        .force('center', d3.forceCenter(width / 2, height / 2))
        .force('collision', d3.forceCollide().radius(30));

    // Create arrow marker
    svg.append('defs').append('marker')
        .attr('id', 'arrowhead')
        .attr('viewBox', '-0 -5 10 10')
        .attr('refX', 20)
        .attr('refY', 0)
        .attr('orient', 'auto')
        .attr('markerWidth', 6)
        .attr('markerHeight', 6)
        .append('path')
        .attr('d', 'M0,-5L10,0L0,5')
        .attr('fill', '#6e7681');

    // Draw links
    const link = g.append('g')
        .attr('class', 'links')
        .selectAll('line')
        .data(validEdges)
        .enter().append('line')
        .attr('class', 'link')
        .attr('stroke', '#999')
        .attr('stroke-width', 1.5)
        .attr('marker-end', 'url(#arrowhead)');

    // Draw nodes
    const node = g.append('g')
        .attr('class', 'nodes')
        .selectAll('g')
        .data(graphData.nodes)
        .enter().append('g')
        .attr('class', 'node')
        .call(d3.drag()
            .on('start', dragstarted)
            .on('drag', dragged)
            .on('end', dragended));

    // Add circles to nodes
    node.append('circle')
        .attr('r', d => 8 + Math.min(getNodeConnections(d.id).length, 10))
        .attr('fill', d => colorScale(d.group))
        .attr('stroke', '#21262d')
        .attr('stroke-width', 2);

    // Add labels to nodes
    node.append('text')
        .attr('dy', -12)
        .attr('text-anchor', 'middle')
        .text(d => d.label);

    // Hover panel (fixed position)
    const hoverInfo = document.getElementById('hover-info');

    // Node interactions
    node.on('mouseover', function (event, d) {
        const connections = getNodeConnections(d.id);

        hoverInfo.innerHTML = `
            <div class="node-name">${d.label}</div>
            <div class="node-meta">${connections.length} connections</div>
            <div class="node-meta">${groupNames[d.group] || 'Group ' + d.group}</div>
        `;

        highlightNode(d.id);
    })
        .on('mouseout', function () {
            hoverInfo.innerHTML = '<p class="placeholder">Hover over a node</p>';
            if (selectedNodeId) {
                highlightNode(selectedNodeId);
            } else {
                resetHighlight();
            }
        })
        .on('click', function (event, d) {
            selectNode(d.id);
        });

    // Update positions on tick
    simulation.on('tick', () => {
        link
            .attr('x1', d => d.source.x)
            .attr('y1', d => d.source.y)
            .attr('x2', d => d.target.x)
            .attr('y2', d => d.target.y);

        node.attr('transform', d => `translate(${d.x},${d.y})`);
    });

    // Selection functions
    function selectNode(id) {
        const d = nodeById.get(id);
        if (!d) return;

        selectedNodeId = id;

        // Update Side Panel
        showNodeDetails(d);

        // Update Visual Selection
        node.classed('selected', n => n.id === id);
        highlightNode(id);

        // Optional: Zoom to node
        // zoomToFitNodes([d]);
    }

    // Expose selectNode to global scope for side-panel links
    window.selectNodeById = selectNode;

    function highlightNode(id) {
        const connectedNodes = new Set();
        connectedNodes.add(id);

        validEdges.forEach(e => {
            const sourceId = e.source.id || e.source;
            const targetId = e.target.id || e.target;
            if (sourceId === id) connectedNodes.add(targetId);
            if (targetId === id) connectedNodes.add(sourceId);
        });

        node.classed('dimmed', n => !connectedNodes.has(n.id));
        node.classed('highlighted', n => connectedNodes.has(n.id) && n.id !== id);

        link.classed('dimmed', e => {
            const sourceId = e.source.id || e.source;
            const targetId = e.target.id || e.target;
            return sourceId !== id && targetId !== id;
        });
        link.classed('highlighted', e => {
            const sourceId = e.source.id || e.source;
            const targetId = e.target.id || e.target;
            return sourceId === id || targetId === id;
        });
    }

    // Drag functions
    function dragstarted(event, d) {
        if (!event.active) simulation.alphaTarget(0.3).restart();
        d.fx = d.x;
        d.fy = d.y;
    }

    function dragged(event, d) {
        d.fx = event.x;
        d.fy = event.y;
    }

    function dragended(event, d) {
        if (!event.active) simulation.alphaTarget(0);
        d.fx = null;
        d.fy = null;
    }

    // Helper functions
    function getNodeConnections(nodeId) {
        return validEdges.filter(e =>
            (e.source.id || e.source) === nodeId ||
            (e.target.id || e.target) === nodeId
        );
    }

    function resetHighlight() {
        node.classed('dimmed', false).classed('highlighted', false);
        link.classed('dimmed', false).classed('highlighted', false);
    }

    function cleanLabel(label) {
        // Replace "(x1)" with "(1)" and " (x2)" with " (2)"
        return label.replace(/\(x(\d+)\)/g, '($1)');
    }

    function showNodeDetails(d) {
        const infoPanel = document.getElementById('node-info');
        const connections = getNodeConnections(d.id);

        const outgoing = connections.filter(e => (e.source.id || e.source) === d.id);
        const incoming = connections.filter(e => (e.target.id || e.target) === d.id);

        // Helper to consolidate relations
        const consolidate = (edges, isOutgoing) => {
            const map = new Map();
            edges.forEach(e => {
                const otherId = isOutgoing ? (e.target.id || e.target) : (e.source.id || e.source);
                if (!map.has(otherId)) {
                    map.set(otherId, { id: otherId, labels: new Set() });
                }
                if (e.label) map.get(otherId).labels.add(cleanLabel(e.label));
            });
            return Array.from(map.values());
        };

        const consolidatedOutgoing = consolidate(outgoing, true);
        const consolidatedIncoming = consolidate(incoming, false);

        let html = `
            <div class="node-detail">
                <div class="label">Name</div>
                <div class="value">${d.label}</div>
            </div>
            <div class="node-detail">
                <div class="label">Group</div>
                <div class="value">${groupNames[d.group] || 'Group ' + d.group}</div>
            </div>
            <div class="node-detail">
                <div class="label">Outgoing (${consolidatedOutgoing.length})</div>
                <ul class="connections-list">
        `;

        consolidatedOutgoing.forEach(c => {
            const targetNode = nodeById.get(c.id);
            const relationStr = Array.from(c.labels).join(', ') || 'connected';
            const displayName = targetNode ? targetNode.label : c.id;

            html += `<li>
                <span class="connection-arrow">→</span>
                <a href="#" class="panel-node-link" onclick="window.selectNodeById('${c.id}'); return false;">${displayName}</a>
                <span class="connection-relation">${relationStr}</span>
            </li>`;
        });

        html += `</ul></div><div class="node-detail">
            <div class="label">Incoming (${consolidatedIncoming.length})</div>
            <ul class="connections-list">`;

        consolidatedIncoming.forEach(c => {
            const sourceNode = nodeById.get(c.id);
            const relationStr = Array.from(c.labels).join(', ') || 'connected';
            const displayName = sourceNode ? sourceNode.label : c.id;

            html += `<li>
                <span class="connection-arrow">←</span>
                <a href="#" class="panel-node-link" onclick="window.selectNodeById('${c.id}'); return false;">${displayName}</a>
                <span class="connection-relation">${relationStr}</span>
            </li>`;
        });

        html += '</ul></div>';

        // Add related bookmarks section
        const nodeBookmarks = typeof bookmarkData !== 'undefined' ? bookmarkData[d.id] : null;

        if (nodeBookmarks && nodeBookmarks.bookmarks && nodeBookmarks.bookmarks.length > 0) {
            html += `
                <div class="node-detail bookmarks-section">
                    <div class="label">Related Bookmarks (${nodeBookmarks.bookmarks.length})</div>
                    <ul class="bookmark-list">
            `;

            nodeBookmarks.bookmarks.forEach(bookmark => {
                const displayTitle = bookmark.title || new URL(bookmark.url).hostname;
                html += `
                    <li class="bookmark-item">
                        <a href="${bookmark.url}" target="_blank" rel="noopener noreferrer" class="bookmark-url">
                            ${displayTitle}
                        </a>
                `;

                if (bookmark.quotes && bookmark.quotes.length > 0) {
                    bookmark.quotes.forEach(quote => {
                        html += `<div class="bookmark-quote">"${quote}"</div>`;
                    });
                }

                html += '</li>';
            });

            html += '</ul></div>';
        } else {
            html += `
                <div class="node-detail">
                    <div class="label">Related Bookmarks</div>
                    <p class="placeholder">No related bookmarks found</p>
                </div>
            `;
        }

        infoPanel.innerHTML = html;
    }

    // Populate group filter (sorted alphabetically by name)
    const uniqueGroups = [...new Set(graphData.nodes.map(n => n.group))]
        .sort((a, b) => {
            const nameA = (groupNames[a] || 'Group ' + a).toLowerCase();
            const nameB = (groupNames[b] || 'Group ' + b).toLowerCase();
            return nameA.localeCompare(nameB);
        });
    const groupFilter = document.getElementById('group-filter');

    if (groupFilter) {
        uniqueGroups.forEach(g => {
            const option = document.createElement('option');
            option.value = g;
            option.textContent = groupNames[g] || `Group ${g}`;
            groupFilter.appendChild(option);
        });

        groupFilter.addEventListener('change', function () {
            const selectedGroup = this.value;
            if (selectedGroup === 'all') {
                node.style('opacity', 1);
                link.style('opacity', 0.4);
                return;
            }
            filterByGroup(parseInt(selectedGroup));
        });
    }

    // Build legend
    const legend = document.getElementById('legend');
    if (legend) {
        uniqueGroups.forEach(g => {
            const item = document.createElement('div');
            item.className = 'legend-item';
            item.innerHTML = `
                <span class="legend-color" style="background: ${colorScale(g)}"></span>
                <span>${groupNames[g] || 'Group ' + g}</span>
            `;
            item.addEventListener('click', () => filterByGroup(g));
            legend.appendChild(item);
        });
    }

    // Search functionality
    const searchInput = document.getElementById('search');
    if (searchInput) {
        searchInput.addEventListener('input', function () {
            const query = this.value.toLowerCase();
            if (!query) {
                node.style('opacity', 1);
                link.style('opacity', 0.4);
                return;
            }

            const matchingNodes = new Set();
            graphData.nodes.forEach(n => {
                if (n.label.toLowerCase().includes(query) || n.id.includes(query)) {
                    matchingNodes.add(n.id);
                }
            });

            node.style('opacity', d => matchingNodes.has(d.id) ? 1 : 0.1);
            link.style('opacity', e => {
                const sourceId = e.source.id || e.source;
                const targetId = e.target.id || e.target;
                return matchingNodes.has(sourceId) || matchingNodes.has(targetId) ? 0.6 : 0.05;
            });
        });
    }

    function filterByGroup(groupId) {
        const groupNodesList = graphData.nodes.filter(n => n.group === groupId);
        const groupNodes = new Set(groupNodesList.map(n => n.id));

        node.style('opacity', d => groupNodes.has(d.id) ? 1 : 0.1);
        link.style('opacity', e => {
            const sourceId = e.source.id || e.source;
            const targetId = e.target.id || e.target;
            return groupNodes.has(sourceId) && groupNodes.has(targetId) ? 0.6 : 0.05;
        });

        if (groupFilter) groupFilter.value = groupId;

        // Auto-zoom to fit the group nodes
        if (groupNodesList.length > 0) {
            zoomToFitNodes(groupNodesList);
        }
    }

    function zoomToFitNodes(nodesToFit) {
        if (nodesToFit.length === 0) return;

        let minX = Infinity, maxX = -Infinity;
        let minY = Infinity, maxY = -Infinity;

        nodesToFit.forEach(n => {
            if (n.x !== undefined && n.y !== undefined) {
                minX = Math.min(minX, n.x);
                maxX = Math.max(maxX, n.x);
                minY = Math.min(minY, n.y);
                maxY = Math.max(maxY, n.y);
            }
        });

        if (minX === Infinity) return;

        const padding = 80;
        const boxWidth = maxX - minX + padding * 2;
        const boxHeight = maxY - minY + padding * 2;
        const centerX = (minX + maxX) / 2;
        const centerY = (minY + maxY) / 2;

        const scale = Math.min(
            width / boxWidth,
            height / boxHeight,
            2
        ) * 0.9;

        const translateX = width / 2 - centerX * scale;
        const translateY = height / 2 - centerY * scale;

        svg.transition()
            .duration(750)
            .call(zoom.transform, d3.zoomIdentity
                .translate(translateX, translateY)
                .scale(scale));
    }

    // Reset button
    const resetBtn = document.getElementById('reset-btn');
    if (resetBtn) {
        resetBtn.addEventListener('click', function () {
            if (searchInput) searchInput.value = '';
            if (groupFilter) groupFilter.value = 'all';
            selectedNodeId = null;
            node.classed('selected', false);
            node.style('opacity', 1);
            link.style('opacity', 0.4);

            svg.transition()
                .duration(750)
                .call(zoom.transform, d3.zoomIdentity);

            simulation.alpha(0.3).restart();
            resetHighlight();
        });
    }

    // === Ontology Explorer Logic ===
    const ontologyBtn = document.getElementById('ontology-btn');
    const ontologyOverlay = document.getElementById('ontology-overlay');
    const closeOntology = document.getElementById('close-ontology');
    const treeContainer = document.getElementById('ontology-tree-container');

    if (ontologyBtn && ontologyOverlay && closeOntology) {
        ontologyBtn.addEventListener('click', () => {
            renderOntologyTree();
            ontologyOverlay.classList.remove('hidden');
        });

        closeOntology.addEventListener('click', () => {
            ontologyOverlay.classList.add('hidden');
        });

        ontologyOverlay.addEventListener('click', (e) => {
            if (e.target === ontologyOverlay) {
                ontologyOverlay.classList.add('hidden');
            }
        });
    }

    function renderOntologyTree() {
        if (typeof ontologyTree === 'undefined') return;
        treeContainer.innerHTML = '';

        Object.entries(ontologyTree).forEach(([level1, themes]) => {
            const categoryDiv = document.createElement('div');
            categoryDiv.className = 'ontology-category';

            const title = document.createElement('div');
            title.className = 'level-1-title';
            title.textContent = level1;
            categoryDiv.appendChild(title);

            const themeList = document.createElement('div');
            themeList.className = 'level-2-list';

            Object.entries(themes).forEach(([themeName, groupIds]) => {
                const themeBtn = document.createElement('div');
                themeBtn.className = 'theme-node';

                const nodesInTheme = graphData.nodes.filter(n => groupIds.includes(n.group));

                themeBtn.innerHTML = `
                    <span>${themeName}</span>
                    <span class="count">${nodesInTheme.length}</span>
                `;

                themeBtn.addEventListener('click', () => {
                    filterByOntologyTheme(groupIds);
                    ontologyOverlay.classList.add('hidden');
                });

                themeList.appendChild(themeBtn);
            });

            categoryDiv.appendChild(themeList);
            treeContainer.appendChild(categoryDiv);
        });
    }

    function filterByOntologyTheme(groupIds) {
        const groupSet = new Set(groupIds);
        const filteredNodes = graphData.nodes.filter(n => groupSet.has(n.group));

        if (filteredNodes.length === 0) return;

        node.style('opacity', d => groupSet.has(d.group) ? 1 : 0.1);
        link.style('opacity', d => (groupSet.has(d.source.group) && groupSet.has(d.target.group)) ? 0.4 : 0.05);

        if (groupFilter) groupFilter.value = 'all';

        zoomToFitNodes(filteredNodes);
    }

    // Handle window resize
    window.addEventListener('resize', function () {
        const newWidth = container.clientWidth;
        const newHeight = container.clientHeight;

        svg.attr('width', newWidth).attr('height', newHeight);
        simulation.force('center', d3.forceCenter(newWidth / 2, newHeight / 2));
        simulation.alpha(0.3).restart();
    });
});
