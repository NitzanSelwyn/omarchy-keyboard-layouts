import QtQuick
import Quickshell.Io
import qs.Commons
import qs.Ui

Panel {
  id: root
  moduleName: "io.github.nitzanselwyn.keyboard-layouts"
  manageIpc: false

  property var anchorItem: null
  property var hostWidget: null
  property var layouts: []
  property string errorText: ""
  readonly property bool busy: loadProcess.running || saveProcess.running

  function open() {
    controller.show()
    load()
  }

  function closeForPopoutSwitch() {
    popoutSwitchClosing = true
    close()
    Qt.callLater(function() { popoutSwitchClosing = false })
  }

  function load() {
    if (!hostWidget || busy) return
    errorText = ""
    loadProcess.command = ["/usr/bin/python3", hostWidget.helperPath, "list"]
    loadProcess.running = true
  }

  function save() {
    if (!hostWidget || busy) return
    if (layouts.length === 0) {
      errorText = "Keep at least one keyboard layout."
      return
    }
    errorText = ""
    saveProcess.command = [
      "/usr/bin/python3", hostWidget.helperPath, "set", layouts.join(",")
    ]
    saveProcess.running = true
  }

  KeyboardPanel {
    id: panel
    anchorItem: root.anchorItem
    owner: root.hostWidget || root
    bar: root.bar
    open: root.opened
    focusTarget: keyCatcher
    contentWidth: panel.fittedContentWidth(Style.space(500))
    contentHeight: panel.fittedContentHeight(content.implicitHeight)

    PanelKeyCatcher {
      id: keyCatcher
      anchors.fill: parent
      onCloseRequested: root.close()

      Column {
        id: content
        width: parent.width
        spacing: Style.space(14)

        Row {
          width: parent.width
          spacing: Style.space(12)

          Text {
            text: "󰌌"
            color: root.barForeground
            font.family: root.bar ? root.bar.fontFamily : Style.font.family
            font.pixelSize: Style.font.display
          }

          Column {
            anchors.verticalCenter: parent.verticalCenter
            spacing: Style.space(2)

            Text {
              text: "Keyboard layouts"
              color: root.barForeground
              font.family: root.bar ? root.bar.fontFamily : Style.font.family
              font.pixelSize: Style.font.title
              font.bold: true
            }

            Text {
              text: "SELECT THE LAYOUTS TO KEEP"
              color: Qt.darker(root.barForeground, 1.4)
              font.family: root.bar ? root.bar.fontFamily : Style.font.family
              font.pixelSize: Style.font.caption
              font.bold: true
              font.letterSpacing: 1.2
            }
          }
        }

        PanelSeparator { foreground: root.barForeground }

        MultiSelect {
          id: picker
          width: parent.width
          label: "LAYOUTS"
          values: root.layouts
          optionsCommand: root.hostWidget
            ? ["/usr/bin/python3", root.hostWidget.helperPath, "choices"] : []
          placeholderText: "Search keyboard layouts"
          noSelectionText: "Choose at least one layout"
          foreground: root.barForeground
          background: root.bar ? root.bar.background : Color.background
          fontFamily: root.bar ? root.bar.fontFamily : Style.font.family
          enabled: !root.busy
          onChanged: function(values) { root.layouts = values }
        }

        Text {
          visible: root.errorText !== ""
          width: parent.width
          text: root.errorText
          color: root.bar ? root.bar.urgent : Color.urgent
          font.family: root.bar ? root.bar.fontFamily : Style.font.family
          font.pixelSize: Style.font.bodySmall
          wrapMode: Text.WordWrap
        }

        Row {
          anchors.right: parent.right
          spacing: Style.space(8)

          Button {
            text: "Cancel"
            bordered: true
            focusable: true
            foreground: root.barForeground
            fontFamily: root.bar ? root.bar.fontFamily : Style.font.family
            onClicked: root.close()
          }

          Button {
            text: root.busy ? "Applying…" : "Apply"
            bordered: true
            focusable: true
            active: true
            enabled: !root.busy && root.layouts.length > 0
            foreground: root.barForeground
            fontFamily: root.bar ? root.bar.fontFamily : Style.font.family
            onClicked: root.save()
          }
        }
      }
    }
  }

  Process {
    id: loadProcess
    command: []
    stdout: StdioCollector { id: loadOut; waitForEnd: true }
    stderr: StdioCollector { id: loadErr; waitForEnd: true }
    onExited: function(exitCode) {
      if (exitCode !== 0) {
        root.errorText = String(loadErr.text || "Could not read keyboard layouts.").trim()
        return
      }
      try {
        var result = JSON.parse(loadOut.text || "{}")
        root.layouts = Array.isArray(result.layouts) ? result.layouts : []
      } catch (error) {
        root.errorText = "The keyboard layout response was invalid."
      }
    }
  }

  Process {
    id: saveProcess
    command: []
    stderr: StdioCollector { id: saveErr; waitForEnd: true }
    onExited: function(exitCode) {
      if (exitCode !== 0) {
        root.errorText = String(saveErr.text || "Could not update keyboard layouts.").trim()
        return
      }
      if (root.hostWidget) root.hostWidget.refresh()
      root.close()
    }
  }
}
