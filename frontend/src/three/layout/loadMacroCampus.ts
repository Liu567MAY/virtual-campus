import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { inspectCampusModel, type CampusModelReport } from '../models/loadCampusModel.ts'
import { canMove, isPositionSafe, type NavigationData, type Point2, type Point3 } from '../player/navigation.ts'
import { BUILDINGS, CAMPUS_BOUNDARY, GREEN_AREAS, LAKE_OUTLINE, LAYOUT_VERSION, ROAD_HEIGHT, SPORTS_FIELDS, SQUARES, createMainRoadGraph } from './campusLayout.ts'
import type { RoadGraph, RoadNode } from './roadGraph.ts'
import { SPORTS_COURTS, createSportsCourt } from './sportsCourts.ts'
import { applyLibraryName } from './libraryName.ts'
import { placeCanteen } from './canteenPlacement.ts'

export interface EntrancePoint { id:string;label:string;buildingId:string;position:Point3;nodeId:string;provisional?:boolean }
export interface MacroCampusResult {
  root:THREE.Group;report:CampusModelReport;navigation:NavigationData;graph:RoadGraph;entrances:EntrancePoint[]
}
const point3 = (p:Point2):Point3 => [p[0],ROAD_HEIGHT,p[1]]
const asPoint = (p:THREE.Vector3):Point3 => [p.x,p.y,p.z]
const group = (name:string,parent:THREE.Object3D):THREE.Group => {const g=new THREE.Group();g.name=name;parent.add(g);return g}
const boxPoints = (box:THREE.Box3):{min:Point3;max:Point3} => ({min:asPoint(box.min),max:asPoint(box.max)})

function sourceMaterial(root:THREE.Object3D,name:string):THREE.Material {
  let found:THREE.Material|undefined
  root.traverse(o=>{if(o instanceof THREE.Mesh) for(const m of Array.isArray(o.material)?o.material:[o.material]) if(m.name===name) found=m})
  if(!found) throw new Error(`旧校园材质缺失：${name}`)
  return found
}

function areaMesh(name:string,points:Point2[],material:THREE.Material,y:number,holes:Point2[][]=[]):THREE.Mesh {
  const shape=new THREE.Shape(points.map(([x,z])=>new THREE.Vector2(x,-z)))
  shape.holes=holes.map(p=>new THREE.Path(p.map(([x,z])=>new THREE.Vector2(x,-z))))
  const geometry=new THREE.ShapeGeometry(shape);geometry.rotateX(-Math.PI/2)
  const mesh=new THREE.Mesh(geometry,material);mesh.name=name;mesh.position.y=y;mesh.receiveShadow=true
  return mesh
}

function addLabel(parent:THREE.Object3D,text:string,position:Point3,provisional=false,width=75):void {
  const canvas=document.createElement('canvas');canvas.width=512;canvas.height=112
  const ctx=canvas.getContext('2d')!;ctx.fillStyle=provisional?'#fff6e6':'#f9fcf7'
  ctx.beginPath();ctx.roundRect(5,5,502,102,18);ctx.fill();ctx.strokeStyle=provisional?'#b99162':'#69887b';ctx.lineWidth=5;ctx.stroke()
  ctx.fillStyle='#29443f';ctx.font='600 60px "Microsoft YaHei", sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(text,256,provisional?42:57,474)
  if(provisional){ctx.fillStyle='#877764';ctx.font='22px "Microsoft YaHei", sans-serif';ctx.fillText('沿用示意资产',256,81)}
  const texture=new THREE.CanvasTexture(canvas);texture.colorSpace=THREE.SRGBColorSpace
  const sprite=new THREE.Sprite(new THREE.SpriteMaterial({map:texture,depthTest:false,depthWrite:false}));sprite.name=`Label_${text}`
  sprite.position.fromArray(position);sprite.scale.set(width,width*112/512,1);sprite.renderOrder=10;parent.add(sprite)
}

function renderRoads(graph:RoadGraph,parent:THREE.Group,main:THREE.Material,walk:THREE.Material):void {
  const nodes=new Map(graph.nodes.map(n=>[n.id,n]));const widths=new Map<string,number>()
  for(const edge of graph.edges){
    const a=nodes.get(edge.from)!.position,b=nodes.get(edge.to)!.position
    const dx=b[0]-a[0],dz=b[1]-a[1],length=Math.hypot(dx,dz)
    const mesh=new THREE.Mesh(new THREE.BoxGeometry(edge.width,ROAD_HEIGHT,length),edge.kind==='MainRoad'?main:walk)
    mesh.position.set((a[0]+b[0])/2,ROAD_HEIGHT/2,(a[1]+b[1])/2);mesh.rotation.y=Math.atan2(dx,dz)
    mesh.name=`road_${edge.id}`;mesh.userData={walkable:true,edgeId:edge.id,from:edge.from,to:edge.to,width:edge.width,kind:edge.kind};mesh.receiveShadow=true;parent.add(mesh)
    for(const id of [edge.from,edge.to]) widths.set(id,Math.max(widths.get(id)??0,edge.width))
  }
  for(const node of graph.nodes){
    const mesh=new THREE.Mesh(new THREE.CylinderGeometry(widths.get(node.id)!/2,widths.get(node.id)!/2,ROAD_HEIGHT,20),main)
    mesh.position.set(node.position[0],ROAD_HEIGHT/2,node.position[1]);mesh.name=`road_junction_${node.id}`
    mesh.userData={walkable:true,nodeId:node.id};mesh.receiveShadow=true;parent.add(mesh)
    const marker=new THREE.Object3D();marker.name=node.id;marker.position.fromArray(point3(node.position));marker.userData={...node,role:'JunctionNode'};parent.add(marker)
  }
}

/** Project each entrance onto an accessible road and split the actual road edge. */
function connectEntrance(graph:RoadGraph,entry:EntrancePoint,nav:NavigationData):void {
  const p:Point2=[entry.position[0],entry.position[2]]
  const lookup=new Map(graph.nodes.map(n=>[n.id,n]))
  const isCourtEntry=entry.buildingId==='OutdoorSportsArea'||SPORTS_COURTS.some(c=>c.id===entry.buildingId)
  const candidates=graph.edges.filter(e=>e.kind==='MainRoad'||(isCourtEntry&&e.id.startsWith('WalkPath_OutdoorSports_Spine_'))).map(edge=>{
    const a=lookup.get(edge.from)!.position,b=lookup.get(edge.to)!.position
    const dx=b[0]-a[0],dz=b[1]-a[1],t=Math.max(0,Math.min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dz)/(dx*dx+dz*dz)))
    const q:Point2=[a[0]+t*dx,a[1]+t*dz]
    return {edge,t,q,distance:Math.hypot(p[0]-q[0],p[1]-q[1])}
  }).sort((a,b)=>a.distance-b.distance)
  const protectedNav={...nav,water:[...nav.water,...GREEN_AREAS]}
  const candidate=candidates.find(c=>c.distance>.01&&canMove(entry.position,point3(c.q),protectedNav,1.05))
  if(!candidate) throw new Error(`无法为 ${entry.label} 建立安全入口道路 (${p.join(',')})`)
  const {edge,t,q}=candidate
  let roadNode:string
  if(t<1e-6) roadNode=edge.from
  else if(t>1-1e-6) roadNode=edge.to
  else {
    roadNode=entry.buildingId==='JingYeBuilding'?'Road_Node_JingYe':`Road_Node_${entry.buildingId}_Access`
    graph.nodes.push({id:roadNode,position:q,label:entry.label+'接入口'})
    graph.edges=graph.edges.filter(e=>e!==edge)
    graph.edges.push({...edge,id:edge.id+'_a_'+entry.buildingId,to:roadNode},{...edge,id:edge.id+'_b_'+entry.buildingId,from:roadNode})
  }
  graph.nodes.push({id:entry.nodeId,position:p,label:entry.label+'入口'})
  graph.edges.push({id:`WalkPath_${entry.buildingId}`,from:roadNode,to:entry.nodeId,width:2,kind:'WalkPath'})
}

// Split real X/T crossings, including nodes on collinear edges. These final edges
// are the only input to both rendering and navigation.
function splitIntersections(graph:RoadGraph):void {
  const cross=(a:Point2,b:Point2)=>a[0]*b[1]-a[1]*b[0]
  const sub=(a:Point2,b:Point2):Point2=>[a[0]-b[0],a[1]-b[1]]
  const original=graph.edges.slice();let counter=0
  const nodeAt=(p:Point2):RoadNode=>{
    let n=graph.nodes.find(n=>Math.hypot(n.position[0]-p[0],n.position[1]-p[1])<.00001)
    if(!n){n={id:`Road_Node_Junction_${++counter}`,position:p,label:'道路交叉口'};graph.nodes.push(n)}return n
  }
  const positions=new Map(graph.nodes.map(n=>[n.id,n.position]))
  for(let i=0;i<original.length;i++)for(let j=i+1;j<original.length;j++){
    const a=positions.get(original[i].from)!,b=positions.get(original[i].to)!,c=positions.get(original[j].from)!,d=positions.get(original[j].to)!
    const r=sub(b,a),s=sub(d,c),den=cross(r,s);if(Math.abs(den)<1e-8)continue
    const t=cross(sub(c,a),s)/den,u=cross(sub(c,a),r)/den
    if(t>=-1e-8&&t<=1+1e-8&&u>=-1e-8&&u<=1+1e-8)nodeAt([a[0]+t*r[0],a[1]+t*r[1]])
  }
  graph.edges=[]
  for(const edge of original){
    const a=positions.get(edge.from)!,b=positions.get(edge.to)!,dx=b[0]-a[0],dz=b[1]-a[1],l2=dx*dx+dz*dz
    const points=graph.nodes.map(n=>({n,t:((n.position[0]-a[0])*dx+(n.position[1]-a[1])*dz)/l2}))
      .filter(({n,t})=>t>=-1e-7&&t<=1+1e-7&&Math.abs((n.position[0]-a[0])*dz-(n.position[1]-a[1])*dx)<1e-5).sort((p,q)=>p.t-q.t)
    for(let i=1;i<points.length;i++)if(points[i].t-points[i-1].t>1e-7)graph.edges.push({...edge,id:points.length===2?edge.id:edge.id+`_segment_${i}`,from:points[i-1].n.id,to:points[i].n.id})
  }
}

export function assembleMacroCampus(legacy:THREE.Group,jingye:THREE.Group,options:{labels?:boolean;canteen?:THREE.Group}={}):MacroCampusResult {
  const labels=options.labels??typeof document!=='undefined'
  const root=new THREE.Group();root.name='Campus_Macro_Layout';root.userData={layoutVersion:LAYOUT_VERSION,reference:'user_north_district_comparison_2026_09_21',north:'-Z',metres:true}
  const buildings=group('Buildings',root),roads=group('Roads_Node_Edge',root),landscape=group('Landscape',root),entranceGroup=group('EntrancePoints',root),labelGroup=group('Labels',root)
  const legacyRecord=group('Legacy_Roads',root);legacyRecord.visible=false;legacyRecord.userData={model:'/models/campus/Campus_Alpha_Integrated.glb',navigation:'/models/campus/campus_navigation.json',restoreUrl:'/?layout=legacy',preserved:true}
  const grass=sourceMaterial(legacy,'Campus_Grass_Sage'),stone=sourceMaterial(legacy,'Campus_Sandstone_Edges'),road=sourceMaterial(legacy,'Campus_Main_Road'),walk=sourceMaterial(legacy,'Campus_Walking_Path'),water=sourceMaterial(legacy,'Campus_Lake_Turquoise')
  const terrain=areaMesh('terrain_macro',CAMPUS_BOUNDARY,grass,0,[LAKE_OUTLINE]);terrain.userData.walkable=true;landscape.add(terrain)
  landscape.add(areaMesh('water_central_lake',LAKE_OUTLINE,water,-.08))
  // Begin on the entrance road inside the gate, clear of the decorative sign base.
  const navigation:NavigationData={boundary:CAMPUS_BOUNDARY.map(p=>[...p]),water:[{name:'中央湖泊',points:LAKE_OUTLINE.map(p=>[...p])}],colliders:[],spawn:[0,ROAD_HEIGHT,-12],landmarks:[],groundHeight:ROAD_HEIGHT,roads:[]}
  const entrances:EntrancePoint[]=[]
  for(const placement of BUILDINGS){
    const wrapper=group('BLDG_'+placement.id,buildings)
    wrapper.position.set(placement.position[0],0,placement.position[1]);wrapper.rotation.y=placement.rotation
    if(placement.instanceScale)wrapper.scale.fromArray(placement.instanceScale)
    wrapper.userData={buildingId:placement.id,label:placement.label,region:placement.region,source:placement.source,provisional:placement.provisional??placement.source.startsWith('Greybox'),sourceScalePreserved:true,scalePreserved:!placement.instanceScale}
    let localEntry:THREE.Vector3
    if(placement.source==='jingye-ac'){
      const source=jingye.getObjectByName('AC_Campus_Root');if(!source)throw new Error('敬业楼保护资产缺少 AC_Campus_Root')
      const asset=source.clone(true);wrapper.add(asset);wrapper.position.y=.025
      if(placement.id==='Library')applyLibraryName(asset)
      localEntry=new THREE.Vector3(...placement.entranceLocal!)
      wrapper.updateWorldMatrix(true,true)
      for(const [index,coords] of [[-21,-13.222,-10,6],[-13.222,21,-6,6],[10.111,21,-44,-6]].entries()){
        const [x1,x2,z1,z2]=coords
        const box=new THREE.Box3(new THREE.Vector3(x1,0,z1),new THREE.Vector3(x2,21.2,z2)).applyMatrix4(wrapper.matrixWorld)
        navigation.colliders.push({name:placement.id+'_Body_'+index,...boxPoints(box)})
      }
      asset.traverse(o=>{
        if(/^AC_Lawn_/.test(o.name)){
          const box=new THREE.Box3().setFromObject(o);box.max.y=2
          navigation.colliders.push({name:placement.id+'_'+o.name,...boxPoints(box)})
        }
      })
    }else if(placement.source==='canteen-ac'){
      if(!options.canteen)throw new Error('1918 食堂模型尚未加载')
      const placed=placeCanteen(options.canteen,wrapper)
      localEntry=placed.entrance
      navigation.colliders.push(...placed.colliders)
      // Pave only this building's recessed approach and front apron. The main
      // road and its navigation edge still come from the shared road graph.
      const forecourt:Point2[]=[[-5.7,14.9],[5.7,14.9],[5.7,24.8],[9,24.8],[9,32.5],[35.5,32.5],[35.5,45],[-35.5,45],[-35.5,32.5],[-9,32.5],[-9,24.8],[-5.7,24.8]]
      const paving=areaMesh('DiningArea_Forecourt',forecourt.map(([x,z])=>{
        const world=wrapper.localToWorld(new THREE.Vector3(x,0,z));return [world.x,world.z]
      }),stone,.06)
      paving.userData={walkable:true,buildingId:'DiningArea',role:'entrance-forecourt'}
      landscape.add(paving)
    }else{
      const source=legacy.getObjectByName(placement.source);if(!source)throw new Error('建筑资产缺失：'+placement.source)
      const asset=source.clone(true);asset.position.set(0,source.position.y,0);asset.rotation.set(0,0,0);wrapper.add(asset)
      asset.updateWorldMatrix(true,true)
      wrapper.position.y-=new THREE.Box3().setFromObject(asset).min.y
      if(placement.entranceLocal) localEntry=new THREE.Vector3(...placement.entranceLocal).multiply(asset.scale)
      else {
        // Generic / greybox assets have no measured doors. Their destination is an
        // explicitly provisional approach outside the +Z facade, never the centre.
        wrapper.updateWorldMatrix(true,true)
        // Multi-material glTF assets can be Groups rather than Meshes. All current
        // placements use cardinal rotations, so this inverse AABB remains exact.
        const b=new THREE.Box3().setFromObject(asset).applyMatrix4(wrapper.matrixWorld.clone().invert())
        localEntry=new THREE.Vector3((b.min.x+b.max.x)/2,0,b.max.z+2)
      }
      wrapper.updateWorldMatrix(true,true)
      const min=asset.userData.body_min,max=asset.userData.body_max
      // Legacy metadata is still Blender (x,y,z), whereas glTF matrices are Y-up.
      const body=min&&max?new THREE.Box3(new THREE.Vector3(min[0],min[2],-max[1]),new THREE.Vector3(max[0],max[2],-min[1])).applyMatrix4(asset.matrixWorld):new THREE.Box3().setFromObject(asset)
      navigation.colliders.push({name:placement.id,...boxPoints(body)})
    }
    wrapper.updateWorldMatrix(true,true)
    const p=wrapper.localToWorld(localEntry);p.y=ROAD_HEIGHT
    const id=placement.entranceId??placement.id+'_Entrance'
    entrances.push({id,label:placement.label,buildingId:placement.id,nodeId:id,position:asPoint(p),provisional:!placement.entranceLocal})
    const b=new THREE.Box3().setFromObject(wrapper)
    if(labels)addLabel(labelGroup,placement.label,[placement.position[0],b.max.y+5,placement.position[1]],wrapper.userData.provisional)
  }
  for(const field of SPORTS_FIELDS){
    const wrapper=group(field.id,buildings),content=group(field.id+'_asset',wrapper)
    legacy.children.filter(o=>o.name.endsWith(field.suffix)).forEach(o=>content.add(o.clone(true)))
    const box=new THREE.Box3().setFromObject(content),center=box.getCenter(new THREE.Vector3())
    content.position.set(-center.x,-box.min.y,-center.z);wrapper.position.set(field.position[0],.02,field.position[1]);wrapper.rotation.y=field.rotation;wrapper.scale.setScalar(field.instanceScale);wrapper.updateWorldMatrix(true,true)
    const obstacle=new THREE.Box3().setFromObject(wrapper);obstacle.max.y=2
    navigation.colliders.push({name:field.id+'_NoThroughRoad',...boxPoints(obstacle)})
    entrances.push({id:field.id+'_Entrance',label:field.label,buildingId:field.id,nodeId:field.id+'_Entrance',position:[field.position[0],ROAD_HEIGHT,obstacle.max.z+2],provisional:true})
    if(labels)addLabel(labelGroup,field.label,[field.position[0],8,field.position[1]],false,55)
  }
  const courts=group('NorthSportsCourts',landscape)
  const courtSurface=sourceMaterial(legacy,'Campus_Sports_Grass'),courtMarking=sourceMaterial(legacy,'Campus_Field_Lines')
  for(const court of SPORTS_COURTS){
    courts.add(createSportsCourt(court,{surface:courtSurface,marking:courtMarking}))
    const [x,z]=court.position,[w,d]=court.size
    navigation.colliders.push({name:court.id+'_NoThroughRoad',min:[x-w/2,0,z-d/2],max:[x+w/2,2,z+d/2]})
    entrances.push({id:court.id+'_Entrance',nodeId:court.id+'_Entrance',buildingId:court.id,label:court.label,position:[x+w/2+2,ROAD_HEIGHT,z],provisional:true})
    if(labels)addLabel(labelGroup,court.label,[x,5,z-d/2-7],false,35)
  }
  const gateSpecs=[
    {id:'SouthGate',prefix:'south_gate_',origin:[-.126,0,0],target:[0,0,0],label:'南大门'},
    {id:'NorthGate',prefix:'north_gate_',origin:[104.126,0,-803.3],target:[170,0,-710],label:'北大门'},
    {id:'WestGate',prefix:'west_gate_',origin:[-580,0,-440.126],target:[-595,0,-340],label:'西大门'},
  ]
  for(const g of gateSpecs){
    const wrapper=group(g.id,buildings);wrapper.position.set(g.target[0]-g.origin[0],0,g.target[2]-g.origin[2])
    for(const source of legacy.children.filter(o=>o.name.startsWith(g.prefix))){
      const clone=source.clone(true);wrapper.add(clone);clone.updateWorldMatrix(true,true)
      if(/(?:_Left_Pillar|_Right_Pillar|_Gate_Name_Board|_Gate_Security_Booth|_Gate_Folding_Barrier)$/.test(clone.name))navigation.colliders.push({name:clone.name,...boxPoints(new THREE.Box3().setFromObject(clone))})
    }
    if(labels)addLabel(labelGroup,g.label,[g.target[0],11,g.target[2]])
  }
  for(const area of GREEN_AREAS){const mesh=areaMesh('green_'+area.name,area.points,grass,.015);mesh.userData.region='protected-green';landscape.add(mesh)}
  for(const square of SQUARES){
    const [x,z]=square.position,[w,d]=square.size
    const mesh=areaMesh(square.id,[[x-w/2,z-d/2],[x+w/2,z-d/2],[x+w/2,z+d/2],[x-w/2,z+d/2]],stone,.03);mesh.userData.walkable=true;landscape.add(mesh)
    if(labels)addLabel(labelGroup,square.label,[x,5,square.id==='OutdoorSportsArea'?z-d/2-20:z],false,square.id==='OutdoorSportsArea'?60:75)
    if(square.id==='CultureSquare'||square.id==='OutdoorSportsArea') entrances.push({id:square.id+'_Entrance',nodeId:square.id+'_Entrance',buildingId:square.id,label:square.label,position:[x+w/2+2,ROAD_HEIGHT,z],provisional:true})
  }
  const graph=createMainRoadGraph()
  for(const entry of entrances)connectEntrance(graph,entry,navigation)
  for(const [id,label,buildingId,p,roadNode] of [
    ['SouthGate_Entrance','南大门','SouthGate',[0,2],'Road_Node_SouthGate'],
    ['NorthGate_Entrance','北大门','NorthGate',[170,-712],'Road_Node_NorthGate'],
    ['WestGate_Entrance','西大门','WestGate',[-597,-340],'Road_Node_WestGate'],
  ] as [string,string,string,Point2,string][]){
    graph.nodes.push({id,position:p,label:label+'入口'});graph.edges.push({id:'WalkPath_'+id,from:id,to:roadNode,kind:'WalkPath',width:1})
    entrances.push({id,label,buildingId,nodeId:id,position:point3(p)})
  }
  splitIntersections(graph)
  const nodes=new Map(graph.nodes.map(n=>[n.id,n]))
  navigation.roads=graph.edges.map(e=>({name:e.id,width:e.width,points:[nodes.get(e.from)!.position,nodes.get(e.to)!.position]}))
  navigation.landmarks=entrances.map(e=>({name:e.label,position:e.id==='SouthGate_Entrance'?[...navigation.spawn]:e.position}))
  for(const entry of entrances){
    const marker=new THREE.Object3D();marker.name=entry.id;marker.position.fromArray(entry.position);marker.userData={...entry,role:'EntrancePoint'};entranceGroup.add(marker)
  }
  renderRoads(graph,roads,road,walk)
  // Relocate existing tree assets around the new blocks; keep their geometry,
  // materials and scale. Reject positions near any approach or main carriageway.
  const trees=group('Reused_Campus_Trees',landscape)
  const templates=['Tree_A','Tree_B','Tree_C'].map(name=>jingye.getObjectByName(name)).filter((o):o is THREE.Object3D=>!!o)
  const treePositions:Point2[]=[]
  const diningForecourt=landscape.getObjectByName('DiningArea_Forecourt')
  const diningForecourtBounds=diningForecourt?new THREE.Box3().setFromObject(diningForecourt).expandByScalar(3):null
  const distanceToRoad=(p:Point2,a:Point2,b:Point2)=>{
    const dx=b[0]-a[0],dz=b[1]-a[1],t=Math.max(0,Math.min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dz)/(dx*dx+dz*dz)))
    return Math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dz)
  }
  for(const edge of graph.edges.filter(e=>e.kind==='MainRoad')){
    const a=nodes.get(edge.from)!.position,b=nodes.get(edge.to)!.position
    const dx=b[0]-a[0],dz=b[1]-a[1],length=Math.hypot(dx,dz)
    if(length<35)continue
    for(const t of [.25,.65])for(const side of [-1,1]){
      const p:Point2=[a[0]+dx*t-dz/length*13*side,a[1]+dz*t+dx/length*13*side]
      if(!templates.length||!isPositionSafe(point3(p),navigation,7)||treePositions.some(q=>Math.hypot(q[0]-p[0],q[1]-p[1])<15))continue
      if(SQUARES.some(s=>Math.abs(p[0]-s.position[0])<s.size[0]/2+7&&Math.abs(p[1]-s.position[1])<s.size[1]/2+7))continue
      if(diningForecourtBounds?.containsPoint(new THREE.Vector3(p[0],0,p[1])))continue
      if(graph.edges.some(e=>distanceToRoad(p,nodes.get(e.from)!.position,nodes.get(e.to)!.position)<e.width/2+6))continue
      const source=templates[treePositions.length%templates.length],tree=source.clone(true)
      tree.position.set(p[0],source.position.y,p[1]);tree.name='Reused_Tree_'+String(treePositions.length+1).padStart(3,'0');trees.add(tree);treePositions.push(p)
      navigation.colliders.push({name:tree.name+'_Trunk',min:[p[0]-.65,0,p[1]-.65],max:[p[0]+.65,2,p[1]+.65]})
    }
  }
  if(labels)addLabel(labelGroup,'中央湖泊',[-48,3,-335])
  root.updateWorldMatrix(true,true)
  root.traverse(o=>{if(o instanceof THREE.Mesh){o.castShadow=o.userData.walkable!==true&&!/^(terrain|water|road|green)/.test(o.name);o.receiveShadow=true}})
  root.userData.graph=graph;root.userData.entrances=entrances;root.userData.greenAreas=GREEN_AREAS
  return {root,report:inspectCampusModel(root),navigation,graph,entrances}
}

export async function loadMacroCampus(onProgress?:(event:ProgressEvent)=>void):Promise<MacroCampusResult>{
  const loader=new GLTFLoader()
  const [legacy,jingye,canteen]=await Promise.all([
    loader.loadAsync('/models/campus/Campus_Alpha_Integrated.glb',onProgress),
    loader.loadAsync('/models/teaching_building_ac_v1.glb'),
    loader.loadAsync('/models/canteen_1918_ac_v1.glb'),
  ])
  return assembleMacroCampus(legacy.scene,jingye.scene,{canteen:canteen.scene})
}
