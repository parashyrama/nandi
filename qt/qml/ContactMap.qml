import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: chart
    property var people: []
    property var groups: visible && typeof contactReview !== "undefined" ? contactReview.points(people) : []
    property var districts: visible && typeof contactReview !== "undefined" ? contactReview.districts() : []
    property var countries: visible && typeof contactReview !== "undefined" ? contactReview.neighbors() : []
    property var mapped: groups.filter(g=>g.coords.length)
    property var pins: {
        const result=[]
        for (const g of mapped) {
            const x=px(g.coords[0]), y=py(g.coords[1])
            const near=result.find(p=>Math.hypot(p.x-x,p.y-y)<36)
            if(near){
                near.count+=g.people.length
                near.confirmed+=g.verified
                near.names.push(g.area)
            }else result.push({x:x,y:y,g:g,count:g.people.length,confirmed:g.verified,names:[g.area]})
        }
        return result
    }
    property var selected: null
    property real zoom: 1
    property real dx: 0
    property real dy: 0
    property real baseUnit: Math.min(plot.width/5.2,(plot.height-86)/6.4)
    property real regionZoom: Math.min((plot.width-32)/32,(plot.height-120)/30)/baseUnit
    property bool regional: false
    property real unit: baseUnit*(regional ? regionZoom : zoom)
    property real originX: plot.width/2+dx+(regional ? (90.35-84.65)*unit*0.92 : 0)
    property real originY: plot.height/2+dy+(regional ? (21.1-23.7)*unit : 0)
    signal chosen(var person)
    function px(lon) { return originX+(lon-90.35)*unit*0.92 }
    function py(lat) { return originY+(23.7-lat)*unit }
    function freePan(){
        if(!regional)return
        const offsetX=originX-plot.width/2, offsetY=originY-plot.height/2
        zoom=regionZoom; regional=false; dx=offsetX; dy=offsetY
    }
    function fitRegion(){selected=null;dx=0;dy=0;regional=true}
    function scaleAt(factor,x,y) {
        freePan()
        if(zoom*factor<=regionZoom){fitRegion();return}
        const next=Math.min(30,zoom*factor)
        const ratio=next/zoom
        dx=(x-plot.width/2)*(1-ratio)+dx*ratio
        dy=(y-plot.height/2)*(1-ratio)+dy*ratio
        zoom=next
    }
    function focusGroup(g){
        selected=g
        if(g.coords.length){
            regional=false
            zoom=Math.max(zoom,9)
            dx=-(g.coords[0]-90.35)*unit*0.92
            dy=(g.coords[1]-23.7)*unit
        }
    }
    function resetView(){regional=false;zoom=1;dx=0;dy=0;selected=null}
    onUnitChanged: base.requestPaint()
    onOriginXChanged: base.requestPaint()
    onOriginYChanged: base.requestPaint()
    onCountriesChanged: base.requestPaint()
    onDxChanged: base.requestPaint()
    onDyChanged: base.requestPaint()
    onDistrictsChanged: base.requestPaint()
    onPeopleChanged: selected=null
    RowLayout {
        anchors.fill:parent;spacing:12
        Rectangle {
            id:plot; Layout.fillWidth:true; Layout.fillHeight:true;clip:true
            color:"#0d252e";radius:12
            Canvas {
                id:base;anchors.fill:parent
                onPaint:{
                    const c=getContext("2d")
                    c.clearRect(0,0,width,height)
                    const wide=chart.unit<chart.baseUnit*0.65
                    function drawShape(district){
                        c.beginPath()
                        for(const ring of district.rings){
                            for(let i=0;i<ring.length;i++){
                                const x=chart.px(ring[i][0]), y=chart.py(ring[i][1])
                                if(i===0)c.moveTo(x,y)
                                else c.lineTo(x,y)
                            }
                            c.closePath()
                        }
                        c.fill();c.stroke()
                    }
                    c.lineWidth=1;c.strokeStyle="#878787"
                    const colors={India:"#454545",Bhutan:"#595959",Nepal:"#515151",Myanmar:"#393939"}
                    for(const country of chart.countries){
                        c.fillStyle=colors[country.name]
                        drawShape(country)
                    }
                    c.fillStyle=wide?"#3d8e7c":"#214443"
                    c.strokeStyle=wide?"#4d9d8c":"#54877e"
                    c.lineWidth=wide?0.45:1
                    for(const district of chart.districts)drawShape(district)
                    c.textAlign="center"
                    c.font="bold 13px Segoe UI";c.fillStyle="#ededed"
                    for(const country of chart.countries){
                        const at=country.center
                        c.fillText(country.name,chart.px(at[0]),chart.py(at[1]))
                    }
                    if(wide){
                        c.fillStyle="#9effe0";c.font="bold 14px Segoe UI"
                        const x=chart.px(90.4),y=chart.py(23.6)
                        c.fillText("Bangladesh",x,y+48)
                        return
                    }
                    if(chart.zoom<2.5){
                        c.fillText("India",chart.px(87.2),chart.py(24.2))
                        c.fillText("India",chart.px(93.15),chart.py(25.05))
                        c.fillText("Myanmar",chart.px(93.8),chart.py(21.6))
                    }
                    c.font="12px Segoe UI";c.fillStyle="#a8c9c3";c.textAlign="center"
                    for(const d of chart.districts){
                        if(chart.zoom>=3 || ["Dhaka","Khulna","Sylhet","Chittagong","Rajshahi","Rangpur"].includes(d.name))
                            c.fillText(d.name,chart.px(d.center[0]),chart.py(d.center[1])+28)
                    }
                }
            }
            MouseArea {
                anchors.fill:parent;cursorShape:pressed?Qt.ClosedHandCursor:Qt.OpenHandCursor
                property real x0
                property real y0
                onPressed:function(e){chart.freePan();x0=e.x-chart.dx;y0=e.y-chart.dy}
                onPositionChanged:function(e){if(pressed){chart.dx=e.x-x0;chart.dy=e.y-y0}}
                onWheel:function(e){chart.scaleAt(e.angleDelta.y>0?1.3:1/1.3,e.x,e.y)}
                onDoubleClicked:function(e){chart.scaleAt(2,e.x,e.y)}
            }
            Repeater {
                model:chart.pins
                Rectangle {
                    required property var modelData
                    width:30;height:30;radius:15
                    x:modelData.x-15;y:modelData.y-15
                    color:modelData.confirmed===modelData.count?"#86f4c4":"#ffd390"
                    border.width:2;border.color:"#112427"
                    Text {anchors.centerIn:parent;color:"#132e32";font.bold:true;text:modelData.count}
                    MouseArea {id:pin;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor;onClicked:{
                        if(modelData.names.length===1)chart.focusGroup(modelData.g)
                        else {chart.focusGroup(modelData.g);chart.selected=null}
                    }}
                    ToolTip.visible:pin.containsMouse
                    ToolTip.text:modelData.names.join(", ")+" · "+modelData.count
                }
            }
            Row {
                anchors.top:parent.top;anchors.left:parent.left;anchors.margins:12;spacing:5
                Button{text:"+";onClicked:chart.scaleAt(1.5,plot.width/2,plot.height/2)}
                Button{text:"−";onClicked:chart.scaleAt(1/1.5,plot.width/2,plot.height/2)}
                Button{text:"Bangladesh"; highlighted:!chart.regional;onClicked:chart.resetView()}
                Button{objectName:"fitRegionButton";text:"Region";highlighted:chart.regional;onClicked:chart.fitRegion()}
            }
            Rectangle {
                anchors.bottom:parent.bottom;width:parent.width;height:48;color:"#e015292e"
                Column {
                    anchors.centerIn:parent;spacing:3
                    Label {text:"Amber: reported   •   Mint: verified areas   •   Drag to pan, scroll to zoom";font.pixelSize:12}
                    Label {text:"BBS / OCHA via geoBoundaries · CC BY 3.0 IGO   |   Natural Earth";color:"#acbfbe";font.pixelSize:11}
                }
            }
        }
        Rectangle {
            Layout.preferredWidth:Math.min(320,chart.width*0.36);Layout.fillHeight:true;radius:12;color:"#1b3035"
            ColumnLayout {
                anchors.fill:parent;anchors.margins:16;spacing:10
                Label {font.pixelSize:22;font.bold:true;text:chart.selected?chart.selected.area:"People by area";textFormat:Text.PlainText}
                Label {Layout.fillWidth:true;wrapMode:Text.Wrap;color:"#b2cdcb";font.pixelSize:13
                    text:chart.selected?"Select a person to review their work and follow-up.":chart.mapped.length+" areas mapped. Pins show area centers, not live locations. Select an area to zoom."}
                Button {visible:!!chart.selected;text:"‹ All areas";onClicked:chart.resetView()}
                ListView {
                    Layout.fillWidth:true;Layout.fillHeight:true;clip:true;spacing:6
                    model:chart.selected?chart.selected.people:chart.groups
                    ScrollBar.vertical:ScrollBar{}
                    delegate:ItemDelegate {
                        required property var modelData
                        width:ListView.view.width-8;height:72
                        onClicked:if(modelData.people)chart.focusGroup(modelData);else chart.chosen(modelData)
                        background:Rectangle{color:parent.hovered?"#305851":"#223d40";radius:9}
                        contentItem:Column {
                            spacing:4
                            Label {textFormat:Text.PlainText;width:parent.width;elide:Text.ElideRight;font.bold:true
                                text:modelData.people?modelData.area+"   ·   "+modelData.people.length:modelData.name||"Name needed"}
                            Label {textFormat:Text.PlainText;width:parent.width;elide:Text.ElideRight;color:"#b5d1cc";font.pixelSize:12
                                text:modelData.people?(modelData.coords.length?modelData.verified+" area confirmations":"Not mapped"):
                                    (modelData.activity||"Work unknown")+" · "+(modelData.availability||"Availability unknown")}
                        }
                    }
                }
            }
        }
    }
}
