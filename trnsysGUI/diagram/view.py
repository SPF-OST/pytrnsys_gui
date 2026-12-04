from __future__ import annotations

import typing as _tp
import pathlib as _pl

import PyQt5.QtCore as _qtc
import PyQt5.QtGui as _qtg
import PyQt5.QtWidgets as _qtw

import trnsysGUI.blockItems.getBlockItem as _gbi
import trnsysGUI.GraphicalItem as _gi
import trnsysGUI.deleteBlockCommand as _dbc
import trnsysGUI.names.undo as _nu
import trnsysGUI.components.ddckFolderHelpers as _dfh

if _tp.TYPE_CHECKING:
    import trnsysGUI.diagram.Editor as _ed

_FIT_MARGIN_FRACTION = 0.03
_MAX_FIT_SCALE = 2.0

_GRID_SIZE = 20
_MIN_DOT_SPACING_PIXELS = 7
_DOT_COLOR = _qtg.QColor("#d6d6d6")
_SNAP_DOT_COLOR = _qtg.QColor("#9a9a9a")
_SELECTION_COLOR = _qtg.QColor("#3b7ddd")
_HANDLE_SIZE_PIXELS = 6

_ZOOM_OVERLAY_STYLE_SHEET = """
#zoomOverlay { background: #ffffff; border: 1px solid #e0e0e0; border-radius: 7px; }
#zoomOverlay QToolButton { border: none; padding: 3px 7px; color: #4d4d4d; border-radius: 4px; }
#zoomOverlay QToolButton:hover { background: #f0f0f0; }
#zoomOverlay QLabel { color: #4d4d4d; min-width: 44px; }
"""


class _ZoomOverlay(_qtw.QFrame):
    """The "- 100% + Fit" box in the bottom right corner of the diagram."""

    def __init__(self, view: "View") -> None:
        super().__init__(view.viewport())
        self._view = view
        self.setObjectName("zoomOverlay")
        self.setStyleSheet(_ZOOM_OVERLAY_STYLE_SHEET)

        zoomOutButton = _qtw.QToolButton(self)
        zoomOutButton.setText("−")
        zoomOutButton.setToolTip("Zoom out")
        zoomOutButton.clicked.connect(lambda: view.zoomBy(1 / 1.2))

        self._label = _qtw.QLabel(self)
        self._label.setAlignment(_qtc.Qt.AlignCenter)

        zoomInButton = _qtw.QToolButton(self)
        zoomInButton.setText("+")
        zoomInButton.setToolTip("Zoom in")
        zoomInButton.clicked.connect(lambda: view.zoomBy(1.2))

        fitButton = _qtw.QToolButton(self)
        fitButton.setText("Fit")
        fitButton.setToolTip("Fit the diagram into the view")
        fitButton.clicked.connect(view.fitDiagramInView)

        layout = _qtw.QHBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)
        layout.setSpacing(0)
        for widget in [zoomOutButton, self._label, zoomInButton, fitButton]:
            layout.addWidget(widget)

        # The view is zoomed from several places (menu, wheel, ...): poll.
        self._timer = _qtc.QTimer(self)
        self._timer.setInterval(250)
        self._timer.timeout.connect(self.updateLabel)
        self._timer.start()
        self.updateLabel()

    def updateLabel(self) -> None:
        self._label.setText(f"{self._view.zoomPercent()} %")

    def place(self) -> None:
        self.adjustSize()
        viewport = self._view.viewport()
        margin = 12
        self.move(
            viewport.width() - self.width() - margin,
            viewport.height() - self.height() - margin,
        )


class View(_qtw.QGraphicsView):
    """
    Displays the items from the Scene. Here, the drag and drop from the library to the View is implemented.

    """

    def __init__(self, scene, editor: _ed.Editor) -> None:  # type: ignore[name-defined]
        super().__init__(scene, editor)

        self.logger = editor.logger
        self._editor = editor

        self.adjustSize()
        self.setRenderHint(_qtg.QPainter.Antialiasing)
        self.setFrameShape(_qtw.QFrame.NoFrame)

        self._hasBeenShown = False

        self.zoomOverlay = _ZoomOverlay(self)

    def zoomPercent(self) -> int:
        return round(self.transform().m11() * 100)

    def zoomBy(self, factor: float) -> None:
        self.scale(factor, factor)

    def resizeEvent(self, event: _qtg.QResizeEvent) -> None:
        super().resizeEvent(event)
        self.zoomOverlay.place()

    def drawBackground(self, painter: _qtg.QPainter, rect: _qtc.QRectF) -> None:
        # Only on screen: exported images go through the scene, which draws the snap grid itself.
        painter.fillRect(rect, _qtc.Qt.white)

        scale = self.transform().m11()
        spacing = _GRID_SIZE
        while spacing * scale < _MIN_DOT_SPACING_PIXELS:
            spacing *= 2
            if spacing > 10_000:
                return

        isSnapping = self._editor.snapGrid
        pen = _qtg.QPen(_SNAP_DOT_COLOR if isSnapping else _DOT_COLOR)
        pen.setWidthF(2 if isSnapping else 1.5)
        pen.setCosmetic(True)
        painter.save()
        painter.setRenderHint(_qtg.QPainter.Antialiasing, False)
        painter.setPen(pen)

        left = int(rect.left()) - int(rect.left()) % spacing
        top = int(rect.top()) - int(rect.top()) % spacing
        right = int(rect.right()) + 1
        bottom = int(rect.bottom()) + 1
        points = _qtg.QPolygon(
            [
                _qtc.QPoint(x, y)
                for x in range(left, right, spacing)
                for y in range(top, bottom, spacing)
            ]
        )
        painter.drawPoints(points)
        painter.restore()

    def drawForeground(self, painter: _qtg.QPainter, rect: _qtc.QRectF) -> None:
        super().drawForeground(painter, rect)

        # Avoid import cycles (BlockItem imports the editor's modules).
        import trnsysGUI.BlockItem as _bi  # pylint: disable=import-outside-toplevel

        selectedBlocks = [
            o
            for o in self._editor.trnsysObj
            if isinstance(o, _bi.BlockItem) and o.isSelected is True
        ]
        if not selectedBlocks:
            return

        scale = self.transform().m11() or 1
        padding = 4 / scale
        handle = _HANDLE_SIZE_PIXELS / scale

        painter.save()
        selectionPen = _qtg.QPen(_SELECTION_COLOR)
        selectionPen.setWidthF(1.25)
        selectionPen.setCosmetic(True)
        selectionPen.setStyle(_qtc.Qt.DashLine)
        handlePen = _qtg.QPen(_SELECTION_COLOR)
        handlePen.setWidthF(1.25)
        handlePen.setCosmetic(True)
        for block in selectedBlocks:
            blockRect = block.mapRectToScene(block.boundingRect())
            blockRect.adjust(-padding, -padding, padding, padding)
            painter.setPen(selectionPen)
            painter.setBrush(_qtc.Qt.NoBrush)
            painter.drawRect(blockRect)
            painter.setPen(handlePen)
            painter.setBrush(_qtc.Qt.white)
            for corner in [
                blockRect.topLeft(),
                blockRect.topRight(),
                blockRect.bottomLeft(),
                blockRect.bottomRight(),
            ]:
                painter.drawRect(
                    _qtc.QRectF(
                        corner.x() - handle / 2,
                        corner.y() - handle / 2,
                        handle,
                        handle,
                    )
                )
        painter.restore()

    def showEvent(self, event: _qtg.QShowEvent) -> None:
        super().showEvent(event)

        if self._hasBeenShown:
            return
        self._hasBeenShown = True

        # Fit once the view has its final size, i.e. after pending layouting
        _qtc.QTimer.singleShot(0, self.fitDiagramInView)

    def getDiagramSceneRect(self) -> _qtc.QRectF:
        """The rectangle enclosing the block items and connections

        Helper items such as the alignment lines are ignored.
        """
        diagramRect = _qtc.QRectF()
        for item in self._editor.trnsysObj:
            itemRect = item.boundingRect() | item.childrenBoundingRect()
            diagramRect |= item.mapRectToScene(itemRect)
        return diagramRect

    def fitDiagramInView(self) -> None:
        diagramRect = self.getDiagramSceneRect()
        if diagramRect.isEmpty():
            return

        margin = _FIT_MARGIN_FRACTION * max(
            diagramRect.width(), diagramRect.height()
        )
        diagramRect.adjust(-margin, -margin, margin, margin)

        self.fitInView(diagramRect, _qtc.Qt.KeepAspectRatio)

        # Don't blow up small diagrams.
        scale = self.transform().m11()
        if scale > _MAX_FIT_SCALE:
            self.resetTransform()
            self.scale(_MAX_FIT_SCALE, _MAX_FIT_SCALE)
            self.centerOn(diagramRect.center())

    def dragEnterEvent(self, event):
        if event.mimeData().hasFormat("component/name"):
            event.accept()

    def dragMoveEvent(self, event):
        if event.mimeData().hasFormat("component/name"):
            event.accept()

    def dropEvent(
        self, event
    ):  # pylint: disable=too-many-branches,too-many-statements
        """Here, the dropped icons create BlockItems/GraphicalItems"""
        if not event.mimeData().hasFormat("component/name"):
            return

        componentType = str(
            event.mimeData().data("component/name"), encoding="utf-8"
        )
        self.logger.debug("name is %s", componentType)

        blockItem = _gbi.createBlockItem(
            componentType, self._editor, self._editor.namesManager
        )

        if _dfh.hasComponentDdckFolder(blockItem):
            _dfh.createComponentDdckFolder(
                blockItem.displayName, _pl.Path(self._editor.projectFolder)
            )

        if not isinstance(blockItem, _gi.GraphicalItem):  # symbols are kept in the editor's graphicalObj
            self._editor.trnsysObj.append(blockItem)

        if componentType == "StorageTank":
            blockItem.setHydraulicLoops(self._editor.hydraulicLoops)
            self._editor.showConfigStorageDlg(blockItem)
        elif componentType == "GenericBlock":
            self._editor.showGenericPortPairDlg(blockItem)

        snapSize = self._editor.snapSize
        if self._editor.snapGrid:
            position = _qtc.QPoint(
                event.pos().x() - event.pos().x() % snapSize,
                event.pos().y() - event.pos().y() % snapSize,
            )
            scenePosition = self.mapToScene(position)
        else:
            scenePosition = self.mapToScene(event.pos())

        blockItem.setPos(scenePosition)
        self.scene().addItem(blockItem)
        if self._editor.isFrozen:  # a component dropped into a frozen diagram stays where it was dropped
            blockItem.setFlag(blockItem.ItemIsMovable, False)

        blockItem.oldPos = blockItem.scenePos()

    def mouseDoubleClickEvent(self, event: _qtg.QMouseEvent) -> None:
        """Components (and the heat exchangers of tanks) open the component
        window; everything else (pipes, ...) its usual dialog."""
        componentItem = self._getComponentItemAt(event.pos())
        if componentItem:
            event.accept()
            self._editor.showComponentWindow(componentItem)
            return

        if self.itemAt(event.pos()) is None:
            # An empty area of the diagram: the project's ddcks.
            event.accept()
            self._editor.mainWindow.showProjectDdckWindow()
            return

        super().mouseDoubleClickEvent(event)

    def _getComponentItemAt(self, position: _qtc.QPoint) -> _tp.Any:
        # Avoid import cycles (these import the editor's modules).
        # pylint: disable=import-outside-toplevel
        import trnsysGUI.BlockItem as _bi
        import trnsysGUI.PortItemBase as _pib
        import trnsysGUI.heatExchanger as _hx

        item = self.itemAt(position)
        while item is not None:
            if isinstance(item, _pib.PortItemBase):
                return None
            if isinstance(item, (_hx.HeatExchanger, _bi.BlockItem)):
                return item
            item = item.parentItem()
        return None

    def wheelEvent(self, event):
        super().wheelEvent(event)
        if int(event.modifiers()) == 0b100000000000000000000000000:
            if event.angleDelta().y() > 0:
                self.scale(1.2, 1.2)
            else:
                self.scale(0.8, 0.8)

    def deleteBlockCom(self, blockItem):
        undoNamesHelper = _nu.UndoNamingHelper.create(
            self._editor.namesManager
        )
        command = _dbc.DeleteBlockCommand(
            blockItem, self._editor, undoNamesHelper
        )
        self._editor.mainWindow.undoStack.push(command)
