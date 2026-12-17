import QtQuick
import QtQuick.Controls

Rectangle {
    id: badge
    property bool small: false
    property var link: typeof mobileLink !== "undefined" ? mobileLink : null
    property var info: link ? link.presence() : ({})
    visible: !!info.phone
    width: small ? 144 : parent.width
    height: small ? 35 : 26
    radius: small ? 12 : 0
    color: info.live ? "#123b36" : "#242e32"
    Timer {
        interval: 750
        running: !!badge.link
        repeat: true
        onTriggered: badge.info = badge.link.presence()
    }
    Rectangle {
        width: 8; height: 8; radius: 4
        x: 10; anchors.verticalCenter: parent.verticalCenter
        color: !badge.info.live ? "#9aa9ad" : badge.info.status === "Connected" ? "#6df0bb" : "#ffd185"
    }
    Text {
        x: 23; width: Math.max(0, parent.width - (badge.small ? 30 : 330))
        anchors.verticalCenter: parent.verticalCenter
        textFormat: Text.PlainText
        horizontalAlignment: Text.AlignHCenter
        elide: Text.ElideRight
        text: badge.small ? (badge.info.phone || "") :
              !badge.info.phone ? "Connect your phone" : "Android  ·  " + badge.info.phone + "  →  " + badge.info.desktop + "  ·  Memory " +
              (badge.info.live ? "connected" : "offline") +
              (badge.info.live && badge.info.status !== "Connected" ? "  ·  " + badge.info.status : "")
        font.pixelSize: 12
        color: "#e6fff5"
        anchors.verticalCenterOffset: badge.small ? -7 : 0
    }
    Text {
        visible: badge.small
        anchors.horizontalCenter: parent.horizontalCenter
        y: 17
        text: "Android · " + (badge.info.status || "")
        font.pixelSize: 11
        color: badge.info.live ? "#92f3cd" : "#b6c1c4"
    }
    HoverHandler { id: hover }
    ToolTip.visible: hover.hovered
    ToolTip.text: (info.phone || "") + " → " + (info.desktop || "") + " · " + (info.status || "")
}
