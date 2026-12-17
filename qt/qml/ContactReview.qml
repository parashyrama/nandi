import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: desk
    title: "Nandi   /   Contact review"
    width: Math.min(1140, screen.width)
    height: Math.min(760, screen.height - 70)
    minimumWidth: 850
    minimumHeight: 500
    color: "#101c20"
    palette.window: color
    palette.base: "#172b30"
    palette.text: "#f3f8f7"
    palette.windowText: "#eef8f6"
    palette.button: "#294147"
    palette.buttonText: "#eef8f6"
    palette.highlight: "#63dbb3"
    palette.highlightedText: "#10231e"
    palette.placeholderText: "#98b3b7"
    font.family: "Segoe UI"
    font.pixelSize: 15
    property var people: []
    property var sections: []
    property var current: ({})
    property int section: 0
    property bool loading: false
    property bool dirty: false
    onDirtyChanged: if (typeof contactReview !== "undefined" && contactReview) contactReview.set_dirty(dirty)
    property bool mapMode: false
    onVisibleChanged: if(typeof contactReview !== "undefined") contactReview.focus_card(current.id||"",visible)
    Connections {
        target: typeof contactReview !== "undefined" ? contactReview : null
        function onEdited(key) {
            if (!desk.visible) return
            if (desk.dirty) {
                desk.message = "Saved data changed. Your unsaved fields have been kept."
                return
            }
            const selected = desk.current.id
            if (desk.refresh()) {
                const updated = desk.people.find(p => p.id === selected)
                if (updated) desk.select(updated)
                desk.message = "Contact updated"
            }
        }
        function onRequested(key, map) {
            if(desk.dirty){desk.message="Save or undo your edits before switching cards.";return}
            desk.openDesk()
            desk.mapMode=map
            search.clear();filter.currentIndex=0
            const found=desk.people.find(p=>p.id===key)
            if(found)desk.select(found)
            if(map)Qt.callLater(function(){
                chart.resetView()
                const g=chart.groups.find(group=>group.people.some(p=>p.id===key))
                if(g)chart.focusGroup(g)
            })
        }
    }
    Dialog {
        id:confirmCall
        title:"Open the phone app?"
        anchors.centerIn:parent
        modal:true
        standardButtons:Dialog.Ok | Dialog.Cancel
        Label {textFormat:Text.PlainText;text:person.text+"   "+phone.text}
        onAccepted:desk.message=contactReview.dial(desk.current.id)?"Dialer requested":"Check number and default phone app."
    }
    property string message: ""
    property string observation: {
        const digits=phone.text.replace(/[^0-9০-৯]/g,"")
        const same=people.filter(p=>p.id!==current.id&&!p.archived)
        if(digits.length>=7 && same.some(p=>p.phone.replace(/[^0-9০-৯]/g,"")===digits))
            return "This number appears on another card. Check who it belongs to."
        if(person.text.trim() && same.some(p=>p.name.trim().toLowerCase()===person.text.trim().toLowerCase()))
            return "Another entry has this name. Check whether they are the same person."
        const missing=[]
        if(!nameOK.checked)missing.push("name")
        if(!phoneOK.checked)missing.push("phone")
        if(!areaOK.checked)missing.push("area")
        return missing.length ? "Check with your source: "+missing.join(", ")+"." : "All three details reviewed."
    }
    property string mint: "#8ee3c2"
    property string muted: "#a3babe"
    property bool phoneAvailable: false
    property bool phoneConnected: false
    property bool transcribing: false
    signal phoneRequested()
    signal developmentRequested()
    function complete(p) { return p.nameOK && p.phoneOK && p.areaOK }
    function refresh() {
        const data = contactReview.load()
        if (data.error) { message=data.error; return false }
        people=data.people
        sections=data.sections
        return true
    }
    function openDesk() {
        if (!visible && refresh()) {
            search.clear(); filter.currentIndex=0
            select(people.find(p=>!p.archived&&!complete(p)) || filtered[0] || contactReview.blank())
        }
        show(); raise(); requestActivate()
    }
    function changed() { if (!loading) { dirty=true; message="Unsaved changes" } }
    function select(p) {
        loading=true
        current=p
        contactReview.focus_card(p.id,visible)
        activity.text=p.activity||""; availability.text=p.availability||""
        section=p.section
        person.text=p.name; phone.text=p.phone; area.text=p.area
        source.text=p.source; notes.text=p.notes
        nameOK.checked=p.nameOK; phoneOK.checked=p.phoneOK; areaOK.checked=p.areaOK
        done.checked=p.followed; archived.checked=p.archived
        dirty=false; loading=false; message=""
        transcript.contentY=0
    }
    function save() {
        if (!dirty) return true
        const next={id:current.id,section:section,name:person.text.trim(),phone:phone.text.trim(),
            activity:activity.text.trim(),availability:availability.text.trim(),area:area.text.trim(),source:source.text.trim(),notes:notes.text.trim(),
            nameOK:nameOK.checked,phoneOK:phoneOK.checked,areaOK:areaOK.checked,
            followed:done.checked,archived:archived.checked}
        const problem=contactReview.save(next)
        if(problem){message=problem;return false}
        if(!refresh())return false
        current=next; dirty=false;message="Saved on this PC"
        return true
    }
    function moveNext() {
        const previous=filtered.findIndex(p=>p.id===current.id)
        if(!save())return
        const queue=filtered
        const i=queue.findIndex(p=>p.id===current.id)
        if(queue.length)select(queue[(i<0?Math.max(0,previous):i+1)%queue.length])
        else message="No more people in this view"
    }
    onClosing: function(event) { if(!save())event.accepted=false }
    property var filtered: people.filter(p=>{
        const q=search.text.trim().toLowerCase()
        if(p.archived !== (filter.currentIndex===4))return false
        if(filter.currentIndex===1&&complete(p))return false
        if(filter.currentIndex===2&&!complete(p))return false
        if(filter.currentIndex===3&&p.followed)return false
        return [p.name,p.phone,p.area,p.source,p.notes,p.activity,p.availability].join(" ").toLowerCase().includes(q)
    }).sort((a,b)=>grouping.currentIndex===0?0:
        (grouping.currentIndex===1?a.source:a.area).localeCompare(grouping.currentIndex===1?b.source:b.area))
    component Heading: Label { color:desk.mint; font.bold:true; font.pixelSize:13; font.letterSpacing:1 }
    component Field: TextField {
        Layout.fillWidth:true; selectByMouse:true; font.pixelSize:17; padding:9
        background:Rectangle{radius:7;color:"#122429";border.color:parent.activeFocus?desk.mint:"#3b5357"}
    }
    component Card: Rectangle { radius:14; color:"#1b3035"; border.color:"#30474b" }
    component Confirm: CheckBox { text:"Verified"; onToggled:desk.changed() }
    component Action: Button {
        font.bold:true; palette.button:"#83dfbb"; palette.buttonText:"#0e2b23"
        leftPadding:15;rightPadding:15
    }
    Shortcut { sequence:"Ctrl+S"; onActivated:desk.save() }
    Shortcut { sequence:"Ctrl+Return"; onActivated:desk.moveNext() }
    ColumnLayout {
        anchors.fill:parent; anchors.margins:18; spacing:12
        RowLayout {
            Layout.fillWidth:true
            Label { text:"Contact review";Layout.rightMargin:12;font.pixelSize:26;font.bold:true }
            Label { Layout.fillWidth:true; color:desk.muted; elide:Text.ElideRight
                text:people.filter(p=>!p.archived&&complete(p)).length+" verified   /   "+people.filter(p=>!p.archived).length+" active" }
            Action { objectName:"areaMapToggle";text:desk.mapMode?"Review cards":"Area map"
                onClicked:if(desk.save()){desk.mapMode=!desk.mapMode;chart.resetView()} }
            Button {
                objectName: "communicationRecordings"
                visible: desk.phoneAvailable
                text: desk.transcribing ? "Transcribing…" : "Phone && recordings"
                onClicked: desk.phoneRequested()
                ToolTip.visible: hovered
                ToolTip.text: desk.phoneConnected ? "Phone connected · View recordings" : "Pair your phone or review recordings"
            }
            Button { text:"Improve this view"; onClicked:if(desk.save())desk.developmentRequested()
                ToolTip.visible:hovered;ToolTip.text:"Prepare a development draft without contact data. Nothing is sent automatically." }
            Action { text:"+ Add person";onClicked:{
                if(!desk.save())return
                desk.mapMode=false
                const item=contactReview.blank(); item.source=source.text;item.section=desk.section
                desk.select(item);person.forceActiveFocus()
            }}
        }
        ContactMap {
            id:chart
            objectName:"contactsMap"
            visible:desk.mapMode
            Layout.fillWidth:true;Layout.fillHeight:true
            people:desk.people
            onChosen:function(person){if(!desk.dirty){desk.mapMode=false;desk.select(person)}}
        }
        RowLayout {
            visible:!desk.mapMode
            Layout.fillWidth:true;Layout.fillHeight:true;spacing:12
            Card {
                Layout.preferredWidth:Math.min(270,desk.width*0.25);Layout.fillHeight:true
                ColumnLayout {
                    anchors.fill:parent;anchors.margins:12;spacing:9
                    Heading {text:"PEOPLE"}
                    Field {id:search;placeholderText:"Name, area or number";font.pixelSize:14}
                    ComboBox {id:filter;Layout.fillWidth:true;model:["All active","Needs review","Verified","Follow up","Archived"]}
                    ComboBox {id:grouping;Layout.fillWidth:true;model:["Recording order","Group by introducer","Group by area"]}
                    ListView {
                        id:list;clip:true;Layout.fillHeight:true;Layout.fillWidth:true;spacing:5
                        model:desk.filtered
                        ScrollBar.vertical: ScrollBar {}
                        delegate:ItemDelegate {
                            required property var modelData
                            required property int index
                            property string groupKey:grouping.currentIndex===1?"source":"area"
                            property bool startGroup:grouping.currentIndex!==0 && (index===0 || modelData[groupKey] !== (desk.filtered[index-1]||{})[groupKey])
                            width:list.width-6;height:startGroup?105:78
                            background:Rectangle {radius:9;color:modelData.id===desk.current.id?"#285b50":parent.hovered?"#243e43":"transparent"}
                            contentItem:Column {
                                spacing:3
                                Label {visible:startGroup; width:parent.width;elide:Text.ElideRight;textFormat:Text.PlainText;color:desk.mint;font.bold:true;text:modelData[groupKey]||"Unknown"}
                                Label {width:parent.width;elide:Text.ElideRight;font.pixelSize:16;font.bold:true;textFormat:Text.PlainText;text:modelData.name||"Name needed"}
                                Label {width:parent.width;elide:Text.ElideRight;font.pixelSize:12;color:desk.muted;textFormat:Text.PlainText;text:(modelData.source||"No source")+"  →  "+(modelData.area||"Area needed")}
                                Label {color:desk.complete(modelData)?desk.mint:"#ffd39d";font.pixelSize:12
                                    text:desk.complete(modelData)?"Verified":([modelData.nameOK,modelData.phoneOK,modelData.areaOK].filter(Boolean).length+" of 3 verified")}
                            }
                            onClicked:if(desk.save())desk.select(modelData)
                        }
                    }
                }
            }
            ColumnLayout {
                Layout.fillWidth:true;Layout.fillHeight:true;spacing:10
                RowLayout {
                    Layout.fillWidth:true;Layout.fillHeight:true;spacing:12
                    Card {
                        Layout.fillHeight:true;Layout.fillWidth:true;Layout.minimumWidth:326
                        ScrollView {
                            id:form;anchors.fill:parent;anchors.margins:15;clip:true;contentWidth:availableWidth
                            ColumnLayout {
                                width:form.availableWidth;spacing:6
                                Heading {text:"PERSONAL DETAILS"}
                                Label {text:"Introduced by";color:desk.muted}
                                Field {id:source;onTextEdited:desk.changed()}
                                RowLayout {Label{text:"Name";Layout.fillWidth:true} Confirm{id:nameOK;enabled:!!person.text.trim()}}
                                Field {id:person;objectName:"reviewName";placeholderText:"Full name";onTextEdited:{nameOK.checked=false;desk.changed()}}
                                RowLayout {Label{text:"Phone";Layout.fillWidth:true} Confirm{id:phoneOK;enabled:!!phone.text.trim()}}
                                Field {id:phone;objectName:"reviewPhone";placeholderText:"Keep leading zeros";onTextEdited:{phoneOK.checked=false;desk.changed()}}
                                RowLayout {Label{text:"Town or district";Layout.fillWidth:true} Confirm{id:areaOK;enabled:!!area.text.trim()}}
                                Field {id:area;placeholderText:"Area shared in conversation";onTextEdited:{areaOK.checked=false;desk.changed()}}
                                Button { text:"Open dialer"; enabled:person.text.trim() && phone.text.trim() && nameOK.checked && phoneOK.checked && !archived.checked
                                    onClicked:if(desk.save())confirmCall.open() }
                                Label {text:"Work or role";color:desk.muted}
                                Field {id:activity;placeholderText:"What they do";onTextEdited:desk.changed()}
                                Label {text:"Reported availability";color:desk.muted}
                                Field {id:availability;placeholderText:"When available • date checked";onTextEdited:desk.changed()}
                                Label {text:"Notes & next follow-up";color:desk.muted}
                                TextArea {id:notes;Layout.fillWidth:true;Layout.minimumHeight:85;wrapMode:TextEdit.Wrap;selectByMouse:true;onTextChanged:desk.changed()
                                    background:Rectangle{radius:7;color:"#122429";border.color:"#3b5357"}}
                                CheckBox {id:done;text:"Follow-up completed";onToggled:desk.changed()}
                                CheckBox {id:archived;text:"Archive this entry";onToggled:desk.changed()}
                            }
                        }
                    }
                    Card {
                        Layout.fillHeight:true;Layout.preferredWidth:Math.max(220,desk.width*0.32)
                        ColumnLayout {
                            anchors.fill:parent;anchors.margins:14;spacing:9
                            Heading {text:"SOURCE TRANSCRIPT"}
                            Label {Layout.fillWidth:true;wrapMode:Text.Wrap;color:desk.muted;font.pixelSize:13;text:"Machine transcription. Check the original before verifying."}
                            RowLayout {
                                Button {text:"‹";enabled:desk.section>0;onClicked:{desk.section--;desk.changed();transcript.contentY=0}}
                                Label {Layout.fillWidth:true;horizontalAlignment:Text.AlignHCenter;text:(sections[desk.section]||"").slice(0,7)}
                                Button {text:"›";enabled:desk.section+1<sections.length;onClicked:{desk.section++;desk.changed();transcript.contentY=0}}
                            }
                            Flickable {
                                id:transcript;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;contentWidth:width;contentHeight:excerpt.height
                                ScrollBar.vertical: ScrollBar {}
                                TextEdit {id:excerpt;width:parent.width-13;readOnly:true;selectByMouse:true;wrapMode:TextEdit.Wrap;color:"#e3eeea";font.pixelSize:18;textFormat:TextEdit.PlainText
                                    text:desk.sections.slice(desk.section,desk.section+2).join("\n\n")}
                            }
                            Label {Layout.fillWidth:true;wrapMode:Text.Wrap;font.pixelSize:13;color:"#ffda9f";text:desk.observation}
                            Label {Layout.fillWidth:true;wrapMode:Text.Wrap;color:desk.muted;font.pixelSize:12;text:phone.text.trim()?"Possible digits • clear phone to choose":"Possible digits • tap to fill, then check"}
                            Flow {
                                Layout.fillWidth:true;Layout.preferredHeight:implicitHeight;spacing:4
                                Repeater {
                                    id:choices
                                    model:excerpt.text?contactReview.numbers(excerpt.text):[]
                                    Button {required property string modelData;width:Math.min(implicitWidth,parent.width);text:modelData;enabled:!phone.text.trim()
                                        onClicked:{phone.text=modelData;phoneOK.checked=false;desk.changed()}}
                                }
                            }
                            Label {visible:choices.count===0; text:"No clear number";color:desk.muted;font.pixelSize:12}
                        }
                    }
                }
                RowLayout {
                    Layout.fillWidth:true
                    Label {Layout.fillWidth:true;wrapMode:Text.Wrap;text:desk.message;color:desk.message.startsWith("Saved")?desk.mint:"#ffd39d";font.pixelSize:13}
                    Button {text:"Undo edits";enabled:desk.dirty;onClicked:desk.select(desk.current)}
                    Button {text:"Save";enabled:desk.dirty;onClicked:desk.save()}
                    Action {text:"Save and next";onClicked:desk.moveNext()}
                }
            }
        }
    }
}
