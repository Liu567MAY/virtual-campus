import type { Point2 } from '../player/navigation.ts'
import type { RoadGraph } from './roadGraph.ts'

// Metres, +X east, -Z north. Interprets the user's reference and September 21
// northern-district correction topologically; these are not surveyed coordinates.
export const LAYOUT_VERSION = 'macro-2026-10-12-canteen-1918'
export const ROAD_HEIGHT = 0.12
export const CAMPUS_BOUNDARY: Point2[] = [[-615,20],[490,20],[490,-740],[-615,-740]]
export const LAKE_OUTLINE: Point2[] = [
  [-125,-463],[108,-463],[125,-425],[116,-377],[127,-342],[118,-294],
  [104,-268],[65,-262],[66,-205],[25,-193],[18,-175],[-53,-183],
  [-80,-230],[-142,-258],[-170,-295],[-237,-310],[-253,-342],[-228,-375],[-184,-410],
]

export interface BuildingPlacement {
  id: string
  label: string
  source: string
  position: Point2
  rotation: number
  instanceScale?: [number,number,number]
  region: 'south' | 'east' | 'west' | 'north'
  entranceId?: string
  entranceLocal?: [number, number, number]
  provisional?: boolean
}

// Source assets remain unchanged. Explicit wrapper scales are limited to the
// northern placeholders the user authorized resizing to fit the revised blocks.
export const BUILDINGS: BuildingPlacement[] = [
  { id:'JingYeBuilding',label:'敬业楼',source:'jingye-ac',position:[190,-313],rotation:-Math.PI/2,region:'east',entranceId:'JingYeBuilding_Entrance',entranceLocal:[12.444444,0,11] },
  { id:'Library',label:'图书馆',source:'jingye-ac',position:[359,-426],rotation:-Math.PI/2,region:'east',entranceId:'Library_Entrance',entranceLocal:[12.444444,0,11] },
  { id:'LeQunBuilding',label:'乐群楼',source:'Building_lequn_building',position:[212,-193],rotation:-Math.PI/2,region:'east',entranceId:'LeQunBuilding_Entrance',entranceLocal:[0,0,4.15] },
  { id:'RongYeBuilding',label:'荣业楼',source:'Building_teaching_building_01',position:[211,-426],rotation:Math.PI/2,region:'east',entranceLocal:[0,0,-18] },
  { id:'ZhenZhiBuilding',label:'真知楼',source:'Building_teaching_building_03',position:[359,-313],rotation:-Math.PI/2,region:'east' },
  { id:'AIEngineering',label:'人工智能工程学院',source:'Building_teaching_building_04',position:[359,-193],rotation:-Math.PI/2,region:'east' },
  { id:'ZhuYuanHu',label:'竹苑湖楼',source:'Building_teaching_building_05',position:[153,-83],rotation:0,region:'south' },
  { id:'FacultyApartment',label:'教师公寓',source:'Building_teaching_building_06',position:[438,-592],rotation:0,region:'north' },
  { id:'AcademicExchange',label:'学术交流中心',source:'Building_teaching_building_03',position:[-163,-105],rotation:0,region:'south',provisional:true },
  { id:'TeacherDevelopment',label:'教师发展中心',source:'Building_teaching_building_04',position:[-163,-72],rotation:0,region:'south',provisional:true },
  { id:'InnovationCollege',label:'创新发展学院',source:'Building_teaching_building_05',position:[-65,-72],rotation:0,region:'south',provisional:true },
  { id:'Administration',label:'行政楼',source:'Building_teaching_building_06',position:[0,-153],rotation:0,region:'south',provisional:true },
  { id:'SportsBuilding',label:'体育馆',source:'Greybox_north_canteen',position:[76,-552],rotation:0,instanceScale:[.85,1,.85],region:'north',entranceId:'SportsBuilding_Entrance',provisional:true },
  { id:'AviationLab',label:'航空实验楼',source:'Building_teaching_building_03',position:[155,-573],rotation:0,instanceScale:[2,1,2],region:'north',provisional:true },
  { id:'DormitoryArea',label:'西北宿舍区',source:'Greybox_dormitory_zone_01',position:[-500,-564],rotation:0,region:'west',entranceId:'DormitoryArea_Entrance' },
  { id:'DormitoryWestMiddle',label:'西侧宿舍区',source:'Greybox_dormitory_zone_02',position:[-500,-422],rotation:0,region:'west' },
  { id:'DormitoryWestSouth',label:'西南宿舍区',source:'Greybox_dormitory_zone_03',position:[-500,-271],rotation:0,region:'west' },
  { id:'DormitoryWestInner',label:'西北内侧宿舍区',source:'Greybox_dormitory_zone_04',position:[-370,-562],rotation:0,instanceScale:[.75,1,.75],region:'west' },
  { id:'TeachingG',label:'教学楼 G 区',source:'Building_teaching_building_02',position:[319,-589],rotation:Math.PI,region:'north',entranceLocal:[0,0,-18],provisional:true },
  { id:'DormitoryBuilding2',label:'宿舍区2栋',source:'Greybox_dormitory_zone_05',position:[-358,-432],rotation:Math.PI/2,region:'west',provisional:true },
  { id:'DiningArea',label:'1918 美食广场',source:'canteen-ac',position:[-353,-289],rotation:0,region:'west',entranceId:'DiningArea_Entrance',entranceLocal:[0,0,16] },
  { id:'B1Apartment',label:'B1 公寓',source:'Building_teaching_building_03',position:[-350,-226],rotation:0,region:'west',provisional:true },
  { id:'B2Apartment',label:'B2 公寓',source:'Building_teaching_building_04',position:[-489,-181],rotation:0,region:'west',provisional:true },
  { id:'InnovationCenter',label:'大学生创新活动中心',source:'Greybox_north_canteen',position:[-296,-104],rotation:0,region:'west',provisional:true },
  { id:'CourierCenter',label:'快递服务中心',source:'Building_teaching_building_05',position:[-295,-665],rotation:0,instanceScale:[2,1,2],region:'west',provisional:true },
  { id:'LogisticsCenter',label:'后勤服务中心',source:'Building_teaching_building_06',position:[-38,-674],rotation:0,instanceScale:[2.4,1,2],region:'north',provisional:true },
]

export const SPORTS_FIELDS = [
  {id:'NewSportsField',label:'新体育场',suffix:'new_sports_field',position:[-72,-553] as Point2,rotation:0,instanceScale:.68},
  {id:'OldSportsField',label:'老体育场',suffix:'old_sports_field',position:[-5,-553] as Point2,rotation:0,instanceScale:.68},
]

export const GREEN_AREAS: {name:string;points:Point2[]}[] = [
  {name:'湖西绿地',points:[[-275,-395],[-245,-410],[-260,-365],[-280,-355]]},
  {name:'湖西南绿地',points:[[-252,-230],[-180,-270],[-130,-238],[-85,-182],[-120,-166],[-202,-175]]},
  {name:'东南绿地',points:[[310,-65],[464,-65],[464,-15],[310,-15]]},
  {name:'北部绿地',points:[[-405,-725],[-345,-725],[-345,-682],[-405,-682]]},
]

export const SQUARES = [
  {id:'CultureSquare',label:'文化广场',position:[-276,-545] as Point2,size:[76,64] as Point2},
  {id:'OutdoorSportsArea',label:'运动场',position:[-195,-652] as Point2,size:[54,92] as Point2},
  {id:'SouthSquare',label:'南门广场',position:[-56,-18] as Point2,size:[75,19] as Point2},
]

export function createMainRoadGraph(): RoadGraph {
  const graph: RoadGraph = {nodes:[],edges:[]}
  const n = (id:string,x:number,z:number,label:string) => {graph.nodes.push({id:'Road_Node_'+id,position:[x,z],label});return 'Road_Node_'+id}
  const e = (a:string,b:string,width=9) => graph.edges.push({id:`MainRoad_${a}_${b}`,from:'Road_Node_'+a,to:'Road_Node_'+b,kind:'MainRoad',width})
  n('SouthGate',0,0,'南大门');n('SouthGateInside',0,-8,'南门内侧');n('SouthMain',0,-40,'南部横向主路');n('LakeSouth',0,-130,'湖南侧分流口')
  n('SouthWest',-230,-40,'南部西口');n('SouthEast',120,-40,'南部东路');n('SouthOuterEast',285,-40,'南部东环路')
  n('LakeSouthWest',-220,-155,'湖西南');n('SouthWestBranch',-170,-130,'南部西分流');n('EastSouth',120,-130,'东教学区南口');n('EastSouthSpine',285,-130,'东区中轴南口');n('EastSouthOuter',435,-130,'东外环南口')
  n('EastSouthBend',120,-205,'湖东南转角');n('LakeEastBend',150,-233,'湖东转角');n('LakeEast',150,-260,'湖东南街口');n('EastTeaching',150,-370,'东教学区');n('LakeNorth',150,-485,'湖东北');
  for (const [prefix,x] of [['EastSpine',285],['EastOuter',435]] as const) {
    n(prefix+'Lower',x,-260,'教学区南横路');n(prefix+'Middle',x,-370,'教学区北横路');n(prefix+'Upper',x,-485,'教学区北边界')
  }
  n('LakeWestSouth',-290,-235,'湖西南弯道');n('LakeWest',-310,-340,'湖西主路');n('LakeWestBend',-300,-415,'湖西北弯道');n('LakeWestNorth',-240,-465,'湖西北');n('LakeNorthWest',-183,-485,'湖北西口')
  n('WestGate',-575,-340,'西大门');n('WestArea',-425,-340,'西生活区');n('WestInnerSouth',-425,-165,'生活区南路');n('WestOuterSouth',-575,-165,'西宿舍南路')
  n('WestInnerNorth',-425,-495,'宿舍北横路');n('WestOuterNorth',-575,-495,'西侧宿舍北路');n('WestToLake',-300,-495,'宿舍2栋北口')
  n('DiningSouthWest',-425,-238,'食堂南路西口');n('DiningSouthEast',-290-20*3/105,-238,'食堂南路环湖接点')
  n('WestInnerTop',-425,-620,'宿舍北部主路');n('WestOuterTop',-575,-620,'西北环路');n('WestTop',-228,-610,'快递与运动场南路')
  n('CultureSouthEast',-230,-510,'文化广场东南弯道');n('SportsApproachSouth',-198,-555,'体育区西侧弯道');n('SportsApproachNorth',-158,-598,'运动场南侧汇入口')
  n('OutdoorSportsAccess',-160,-598-12*2/70,'运动场步道接入口')
  n('CourtWalkNorth',-160,-682,'篮球场外侧步道');n('CourtWalkMiddle',-160,-654,'排球场外侧步道');n('CourtWalkSouth',-160,-627,'网球场外侧步道')
  n('SportsWest',-110,-625,'体育区西北');n('Sports',97,-485,'体育馆南口');n('SportsNorth',76,-625,'体育区北路');n('NorthCenter',170,-625,'北门内侧路口');n('NorthGate',170,-710,'北大门');n('NorthGateInside',170,-702,'北门内侧')
  n('EastNorth',210,-530,'东教学区北口');n('EastNorthBend',210,-485,'东区北路');n('NorthEastLink',210,-625,'体育区东北');n('TeachingGWest',210,-710,'教学G区西北');n('TeachingGNorth',405,-710,'教学G区北路');n('TeachingGEast',405,-530,'教学G区东南')
  n('EastNorthOuter',435,-530,'东环路北口');n('NorthOuter',472,-530,'教师公寓南路');n('NorthOuterTop',472,-710,'东北环路')
  e('SouthGate','SouthGateInside',1);e('SouthGateInside','SouthMain');e('SouthMain','LakeSouth')
  e('SouthWest','SouthMain',11);e('SouthMain','SouthEast',11);e('SouthEast','SouthOuterEast',11)
  e('SouthOuterEast','EastSouthSpine');e('LakeSouth','SouthWestBranch');e('SouthWestBranch','LakeSouthWest');e('LakeSouthWest','SouthWest')
  e('LakeSouth','EastSouth',11);e('EastSouth','EastSouthSpine',11);e('EastSouthSpine','EastSouthOuter',11)
  e('EastSouth','EastSouthBend');e('EastSouthBend','LakeEastBend');e('LakeEastBend','LakeEast');e('LakeEast','EastTeaching');e('EastTeaching','LakeNorth')
  e('EastSouthSpine','EastSpineLower');e('EastSpineLower','EastSpineMiddle');e('EastSpineMiddle','EastSpineUpper')
  e('EastSouthOuter','EastOuterLower');e('EastOuterLower','EastOuterMiddle');e('EastOuterMiddle','EastOuterUpper')
  e('LakeEast','EastSpineLower');e('EastSpineLower','EastOuterLower');e('EastTeaching','EastSpineMiddle');e('EastSpineMiddle','EastOuterMiddle')
  e('LakeNorth','EastNorthBend');e('EastNorthBend','EastSpineUpper');e('EastSpineUpper','EastOuterUpper')
  e('LakeSouthWest','LakeWestSouth');e('LakeWestSouth','LakeWest');e('LakeWest','LakeWestBend');e('LakeWestBend','LakeWestNorth');e('LakeWestNorth','LakeNorthWest')
  e('LakeNorthWest','Sports');e('Sports','LakeNorth')
  e('WestGate','WestArea');e('WestArea','LakeWest');e('WestGate','WestOuterSouth');e('WestOuterSouth','WestInnerSouth');e('WestInnerSouth','LakeWestSouth');e('WestInnerSouth','WestArea')
  // Both endpoints lie on existing streets and become real T junctions when split.
  e('DiningSouthWest','DiningSouthEast',6)
  e('WestArea','WestInnerNorth');e('WestGate','WestOuterNorth');e('WestOuterNorth','WestInnerNorth');e('WestInnerNorth','WestToLake');e('WestToLake','LakeWestNorth')
  e('WestOuterNorth','WestOuterTop');e('WestInnerNorth','WestInnerTop');e('WestOuterTop','WestInnerTop');e('WestInnerTop','WestTop');e('WestTop','SportsApproachNorth')
  // The reference road bends northeast between CultureSquare and the stadiums.
  e('WestToLake','CultureSouthEast');e('CultureSouthEast','SportsApproachSouth');e('SportsApproachSouth','SportsApproachNorth');e('SportsApproachNorth','SportsWest')
  e('SportsWest','SportsNorth');e('SportsNorth','NorthCenter');e('NorthCenter','NorthGateInside',7);e('NorthGateInside','NorthGate',1)
  for(const [i,[from,to]] of [['CourtWalkNorth','CourtWalkMiddle'],['CourtWalkMiddle','CourtWalkSouth'],['CourtWalkSouth','OutdoorSportsAccess']].entries()) {
    graph.edges.push({id:'WalkPath_OutdoorSports_Spine_'+i,from:'Road_Node_'+from,to:'Road_Node_'+to,kind:'WalkPath',width:2})
  }
  e('NorthCenter','NorthEastLink');e('NorthEastLink','EastNorth');e('EastNorth','EastNorthBend');e('NorthEastLink','TeachingGWest')
  e('TeachingGWest','TeachingGNorth');e('TeachingGNorth','NorthOuterTop');e('TeachingGNorth','TeachingGEast');e('NorthOuterTop','NorthOuter');e('NorthOuter','EastNorthOuter');e('EastNorthOuter','TeachingGEast');e('TeachingGEast','EastNorth')
  e('EastNorthOuter','EastOuterUpper');e('WestInnerSouth','LakeSouthWest')
  return graph
}
