# =============================================================================
# Copyright (C) 2026 pyfa contributors
#
# This file is part of pyfa.
#
# pyfa is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# pyfa is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with pyfa.  If not, see <http://www.gnu.org/licenses/>.
# =============================================================================

# noinspection PyPackageRequirements
import wx
# noinspection PyPackageRequirements
import wx.grid

import gui.globalEvents as GE
import gui.mainFrame
from gui.auxWindow import AuxiliaryFrame
from gui.utils.dark import bindBackgroundToTheme, themedColor
from service.fit import Fit
from service.price import Price
from service.settings import MarketPriceSettings, SettingsProvider

_t = wx.GetTranslation


def _number(value):
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _safe(getter):
    def wrapper(fit):
        if fit is None:
            return None
        try:
            return _number(getter(fit))
        except (KeyboardInterrupt, SystemExit):
            raise
        except Exception:
            return None
    return wrapper


def _shipAttr(attribute):
    def getter(fit):
        return fit.ship.getModifiedItemAttr(attribute)
    return getter


def _totalDamage(getter):
    def wrapper(fit):
        value = getter(fit)
        return getattr(value, "total", value)
    return wrapper


def _resistance(tankType, damageType):
    suffix = "%sDamageResonance" % damageType.capitalize()
    attribute = suffix[0].lower() + suffix[1:] if tankType == "hull" else tankType + suffix

    def getter(fit):
        resonance = fit.ship.getModifiedItemAttr(attribute)
        return (1 - resonance) * 100
    return getter


def _tankStat(name):
    def getter(fit):
        return fit.tank[name]
    return getter


def _remoteRep(kind):
    def getter(fit):
        return getattr(fit.getRemoteReps(), kind)
    return getter


def _shipPrice(fit):
    return fit.ship.item.price.price or 0


def _fittingPrice(fit):
    return sum(module.item.price.price or 0 for module in fit.modules if not module.isEmpty)


def _characterPrice(fit):
    total = sum(booster.item.price.price or 0 for booster in fit.boosters)
    total += sum(implant.item.price.price or 0 for implant in fit.appliedImplants)
    return total


def _cargoPrice(fit):
    return sum((cargo.item.price.price or 0) * cargo.amount for cargo in fit.cargo)


def _fitPrice(fit):
    settings = MarketPriceSettings.getInstance()
    total = _shipPrice(fit) + _fittingPrice(fit)
    if settings.get("drones"):
        total += sum((drone.item.price.price or 0) * drone.amount for drone in fit.drones)
        total += sum((fighter.item.price.price or 0) * fighter.amount for fighter in fit.fighters)
    if settings.get("cargo"):
        total += _cargoPrice(fit)
    if settings.get("character"):
        total += _characterPrice(fit)
    return total


class _Stat:
    def __init__(self, label, getter, direction=1, digits=0):
        self.label = label
        self.getter = _safe(getter)
        self.direction = direction
        self.digits = digits


STATS = (
    _Stat(_t("Weapon DPS"), _totalDamage(lambda fit: fit.getWeaponDps()), direction=1, digits=1),
    _Stat(_t("Drone DPS"), _totalDamage(lambda fit: fit.getDroneDps()), direction=1, digits=1),
    _Stat(_t("Combined DPS"), _totalDamage(lambda fit: fit.getTotalDps()), direction=1, digits=1),
    _Stat(_t("Volley"), _totalDamage(lambda fit: fit.getTotalVolley()), direction=1, digits=0),
    _Stat(_t("EHP"), lambda fit: sum(v for v in fit.ehp.values() if v is not None), direction=1, digits=0),
    _Stat(_t("Shield EHP"), lambda fit: fit.ehp["shield"], direction=1, digits=0),
    _Stat(_t("Armor EHP"), lambda fit: fit.ehp["armor"], direction=1, digits=0),
    _Stat(_t("Hull EHP"), lambda fit: fit.ehp["hull"], direction=1, digits=0),
    _Stat(_t("HP"), lambda fit: sum(v for v in fit.hp.values() if v is not None), direction=1, digits=0),
    _Stat(_t("Shield HP"), lambda fit: fit.hp["shield"], direction=1, digits=0),
    _Stat(_t("Armor HP"), lambda fit: fit.hp["armor"], direction=1, digits=0),
    _Stat(_t("Hull HP"), lambda fit: fit.hp["hull"], direction=1, digits=0),
    _Stat(_t("Shield EM Resist (%)"), _resistance("shield", "em"), direction=1, digits=1),
    _Stat(_t("Shield Thermal Resist (%)"), _resistance("shield", "thermal"), direction=1, digits=1),
    _Stat(_t("Shield Kinetic Resist (%)"), _resistance("shield", "kinetic"), direction=1, digits=1),
    _Stat(_t("Shield Explosive Resist (%)"), _resistance("shield", "explosive"), direction=1, digits=1),
    _Stat(_t("Armor EM Resist (%)"), _resistance("armor", "em"), direction=1, digits=1),
    _Stat(_t("Armor Thermal Resist (%)"), _resistance("armor", "thermal"), direction=1, digits=1),
    _Stat(_t("Armor Kinetic Resist (%)"), _resistance("armor", "kinetic"), direction=1, digits=1),
    _Stat(_t("Armor Explosive Resist (%)"), _resistance("armor", "explosive"), direction=1, digits=1),
    _Stat(_t("Hull EM Resist (%)"), _resistance("hull", "em"), direction=1, digits=1),
    _Stat(_t("Hull Thermal Resist (%)"), _resistance("hull", "thermal"), direction=1, digits=1),
    _Stat(_t("Hull Kinetic Resist (%)"), _resistance("hull", "kinetic"), direction=1, digits=1),
    _Stat(_t("Hull Explosive Resist (%)"), _resistance("hull", "explosive"), direction=1, digits=1),
    _Stat(_t("Passive Shield Regen (HP/s)"), _tankStat("passiveShield"), direction=1, digits=1),
    _Stat(_t("Active Shield Regen (HP/s)"), _tankStat("shieldRepair"), direction=1, digits=1),
    _Stat(_t("Armor Repair (HP/s)"), _tankStat("armorRepair"), direction=1, digits=1),
    _Stat(_t("Capacitor (GJ)"), _shipAttr("capacitorCapacity"), direction=1, digits=0),
    _Stat(_t("Cap Recharge (GJ/s)"), lambda fit: fit.capRecharge, direction=1, digits=2),
    _Stat(_t("Max Speed (m/s)"), lambda fit: fit.maxSpeed, direction=1, digits=1),
    _Stat(_t("Align Time (s)"), lambda fit: fit.alignTime, direction=-1, digits=2),
    _Stat(_t("Signature Radius (m)"), _shipAttr("signatureRadius"), direction=-1, digits=1),
    _Stat(_t("Scan Resolution (mm)"), _shipAttr("scanResolution"), direction=1, digits=0),
    _Stat(_t("Target Range (m)"), lambda fit: fit.maxTargetRange, direction=1, digits=0),
    _Stat(_t("Max Targets"), lambda fit: fit.maxTargets, direction=1, digits=0),
    _Stat(_t("Sensor Strength"), lambda fit: fit.scanStrength, direction=1, digits=1),
    _Stat(_t("Warp Speed (AU/s)"), lambda fit: fit.warpSpeed, direction=1, digits=2),
    _Stat(_t("Probe Size"), lambda fit: fit.probeSize, direction=-1, digits=3),
    _Stat(_t("Mining Yield (m\u00B3/s)"), lambda fit: fit.totalYield, direction=1, digits=2),
    _Stat(_t("Cargo Capacity (m\u00B3)"), _shipAttr("capacity"), direction=1, digits=0),
    _Stat(_t("Remote Shield Rep (HP/s)"), _remoteRep("shield"), direction=1, digits=1),
    _Stat(_t("Remote Armor Rep (HP/s)"), _remoteRep("armor"), direction=1, digits=1),
    _Stat(_t("Remote Hull Rep (HP/s)"), _remoteRep("hull"), direction=1, digits=1),
    _Stat(_t("Remote Cap Transfer (GJ/s)"), _remoteRep("capacitor"), direction=1, digits=1),
    _Stat(_t("Ship Price (ISK)"), _shipPrice, direction=-1, digits=0),
    _Stat(_t("Fit Price (ISK)"), _fittingPrice, direction=-1, digits=0),
    _Stat(_t("Character Price (ISK)"), _characterPrice, direction=-1, digits=0),
    _Stat(_t("Cargo Price (ISK)"), _cargoPrice, direction=-1, digits=0),
    _Stat(_t("Total Price (ISK)"), _fitPrice, direction=-1, digits=0),
)


class FitStatsComparisonFrame(AuxiliaryFrame):
    _instance = None

    def __init__(self, parent):
        super().__init__(
            parent=parent,
            id=wx.ID_ANY,
            title=_t("Fit stats comparison"),
            resizeable=True)

        self.mainFrame = gui.mainFrame.MainFrame.getInstance()
        self.fitIDs = []
        self.choiceFitIDs = []
        self.selectedRow = 0
        self.priceFetchPending = False
        self.priceRequested = set()
        self.settings = SettingsProvider.getInstance().getSettings(
            "pyfaFitStatsComparisonSettings", {"hiddenColumns": {}})
        self.hiddenStatIndexes = self._loadHiddenStatIndexes()

        self.SetMinSize((720, 360))
        self.SetSize((1080, 520))

        mainSizer = wx.BoxSizer(wx.VERTICAL)

        topSizer = wx.BoxSizer(wx.HORIZONTAL)
        topSizer.Add(wx.StaticText(self, wx.ID_ANY, _t("Add open fit:")), 0,
                     wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)

        self.fitChoice = wx.Choice(self, wx.ID_ANY, size=(280, -1))
        topSizer.Add(self.fitChoice, 1, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)

        self.addBtn = wx.Button(self, wx.ID_ANY, _t("Add"), style=wx.BU_EXACTFIT)
        self.addBtn.Bind(wx.EVT_BUTTON, self._onAdd)
        topSizer.Add(self.addBtn, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)

        self.addActiveBtn = wx.Button(self, wx.ID_ANY, _t("Add Active Fit"), style=wx.BU_EXACTFIT)
        self.addActiveBtn.Bind(wx.EVT_BUTTON, self._onAddActive)
        topSizer.Add(self.addActiveBtn, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)

        self.addAllBtn = wx.Button(self, wx.ID_ANY, _t("Add All Open Fits"), style=wx.BU_EXACTFIT)
        self.addAllBtn.Bind(wx.EVT_BUTTON, self._onAddAll)
        topSizer.Add(self.addAllBtn, 0, wx.ALIGN_CENTER_VERTICAL)

        mainSizer.Add(topSizer, 0, wx.EXPAND | wx.ALL, 6)

        actionSizer = wx.BoxSizer(wx.HORIZONTAL)

        self.removeBtn = wx.Button(self, wx.ID_ANY, _t("Remove Selected"), style=wx.BU_EXACTFIT)
        self.removeBtn.Bind(wx.EVT_BUTTON, self._onRemove)
        actionSizer.Add(self.removeBtn, 0, wx.RIGHT, 4)

        self.referenceBtn = wx.Button(self, wx.ID_ANY, _t("Set Reference"), style=wx.BU_EXACTFIT)
        self.referenceBtn.SetToolTip(wx.ToolTip(
            _t("Move the selected fit to the top and use it as the comparison baseline")))
        self.referenceBtn.Bind(wx.EVT_BUTTON, self._onSetReference)
        actionSizer.Add(self.referenceBtn, 0, wx.RIGHT, 4)

        self.clearBtn = wx.Button(self, wx.ID_ANY, _t("Clear all"), style=wx.BU_EXACTFIT)
        self.clearBtn.Bind(wx.EVT_BUTTON, self._onClear)
        actionSizer.Add(self.clearBtn, 0, wx.RIGHT, 12)

        self.onlyDifferent = wx.CheckBox(self, wx.ID_ANY, _t("Only different stats"))
        self.onlyDifferent.SetValue(False)
        self.onlyDifferent.Bind(wx.EVT_CHECKBOX, self._onOnlyDifferent)
        actionSizer.Add(self.onlyDifferent, 0, wx.ALIGN_CENTER_VERTICAL)

        actionSizer.AddStretchSpacer()

        self.refreshBtn = wx.Button(self, wx.ID_ANY, _t("Refresh"), style=wx.BU_EXACTFIT)
        self.refreshBtn.Bind(wx.EVT_BUTTON, self._onRefresh)
        actionSizer.Add(self.refreshBtn, 0, wx.ALIGN_CENTER_VERTICAL)

        mainSizer.Add(actionSizer, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)

        self.grid = wx.grid.Grid(self, wx.ID_ANY)
        self.grid.CreateGrid(0, 0)
        self.grid.EnableEditing(False)
        self.grid.SetRowLabelSize(0)
        self.grid.SetSelectionMode(wx.grid.Grid.SelectRows)
        self.grid.SetDefaultCellAlignment(wx.ALIGN_RIGHT, wx.ALIGN_CENTER)
        self.grid.SetColLabelAlignment(wx.ALIGN_CENTER, wx.ALIGN_CENTER)
        self.grid.Bind(wx.grid.EVT_GRID_SELECT_CELL, self._onSelectCell)
        self.grid.Bind(wx.grid.EVT_GRID_COL_AUTO_SIZE, self._onColAutoSize)
        self.grid.Bind(wx.grid.EVT_GRID_LABEL_LEFT_DCLICK, self._onLabelDoubleClick)
        self.grid.Bind(wx.grid.EVT_GRID_LABEL_RIGHT_CLICK, self._onLabelRightClick)
        self.grid.GetGridWindow().Bind(wx.EVT_MOUSEWHEEL, self._onGridMouseWheel)
        mainSizer.Add(self.grid, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)

        self.statusLabel = wx.StaticText(self, wx.ID_ANY, "")
        mainSizer.Add(self.statusLabel, 0, wx.EXPAND | wx.ALL, 6)

        self.SetSizer(mainSizer)
        bindBackgroundToTheme(self, wx.SYS_COLOUR_BTNFACE)
        self._applyThemeColors()

        self.defaultTextColor = wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT)
        self.betterColor = themedColor((0, 128, 0), (0, 200, 80))
        self.worseColor = themedColor((200, 0, 0), (255, 100, 100))
        self.labelBackground = wx.SystemSettings.GetColour(wx.SYS_COLOUR_BTNFACE)

        self.mainFrame.Bind(GE.FIT_CHANGED, self._onFitChanged)
        self.mainFrame.Bind(GE.FIT_RENAMED, self._onFitChanged)
        self.mainFrame.Bind(GE.FIT_REMOVED, self._onFitRemoved)
        self.Bind(wx.EVT_CLOSE, self._onClose)
        self.Bind(wx.EVT_SYS_COLOUR_CHANGED, self._onSysColorChanged)

        activeFit = self.mainFrame.getActiveFit()
        if activeFit is not None:
            self.fitIDs.append(activeFit)

        self._refreshChoice()
        self._refreshGrid()
        self.Layout()
        self.CentreOnParent()

    def _applyThemeColors(self):
        bg = wx.SystemSettings.GetColour(wx.SYS_COLOUR_LISTBOX)
        fg = wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT)
        headerBg = wx.SystemSettings.GetColour(wx.SYS_COLOUR_BTNFACE)
        self.grid.SetDefaultCellBackgroundColour(bg)
        self.grid.SetDefaultCellTextColour(fg)
        self.grid.SetLabelBackgroundColour(headerBg)
        self.grid.SetLabelTextColour(fg)
        self.grid.SetGridLineColour(wx.SystemSettings.GetColour(wx.SYS_COLOUR_3DLIGHT))

    def _onSysColorChanged(self, event):
        self._applyThemeColors()
        self.defaultTextColor = wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT)
        self.betterColor = themedColor((0, 128, 0), (0, 200, 80))
        self.worseColor = themedColor((200, 0, 0), (255, 100, 100))
        self.labelBackground = wx.SystemSettings.GetColour(wx.SYS_COLOUR_BTNFACE)
        self._refreshGrid()
        event.Skip()

    def _fitLabel(self, fit):
        if fit is None:
            return ""
        shipName = getattr(fit, "shipName", "") or ""
        try:
            shipName = fit.ship.item.name or shipName
        except (KeyboardInterrupt, SystemExit):
            raise
        except Exception:
            pass
        name = fit.name or _t("Unnamed fit")
        if shipName:
            return "%s: %s" % (shipName, name)
        return name

    def _openFitIDs(self):
        result = []
        pages = getattr(self.mainFrame.fitMultiSwitch, "_pages", [])
        for page in pages:
            getter = getattr(page, "getActiveFit", None)
            if getter is None:
                continue
            fitID = getter()
            if fitID is not None and fitID not in result:
                result.append(fitID)
        return result

    def _refreshChoice(self):
        selection = self.fitChoice.GetSelection()
        self.fitChoice.Clear()
        self.choiceFitIDs = []
        sFit = Fit.getInstance()
        for fitID in self._openFitIDs():
            fit = sFit.getFit(fitID, basic=True)
            if fit is None:
                continue
            self.choiceFitIDs.append(fitID)
            label = self._fitLabel(fit)
            if fitID in self.fitIDs:
                label = "%s (%s)" % (label, _t("added"))
            self.fitChoice.Append(label)
        if self.fitChoice.GetCount():
            if 0 <= selection < self.fitChoice.GetCount():
                self.fitChoice.SetSelection(selection)
            else:
                self.fitChoice.SetSelection(0)
        self.addBtn.Enable(bool(self.choiceFitIDs))
        self.addActiveBtn.Enable(self.mainFrame.getActiveFit() is not None)
        self.addAllBtn.Enable(bool(self.choiceFitIDs))

    def _refreshGrid(self):
        self.grid.BeginBatch()
        try:
            if self.grid.GetNumberRows():
                self.grid.DeleteRows(0, self.grid.GetNumberRows())
            if self.grid.GetNumberCols():
                self.grid.DeleteCols(0, self.grid.GetNumberCols())

            sFit = Fit.getInstance()
            fits = []
            for fitID in list(self.fitIDs):
                fit = sFit.getFit(fitID)
                if fit is None:
                    self.fitIDs.remove(fitID)
                    continue
                fits.append(fit)

            self._updatePrices(fits)
            values = [[stat.getter(fit) for stat in STATS] for fit in fits]
            referenceValues = values[0] if values else None

            statIndexes = [
                index for index in range(len(STATS))
                if index not in self.hiddenStatIndexes
            ]
            if self.onlyDifferent.GetValue() and len(fits) > 1:
                statIndexes = [
                    index for index in statIndexes
                    if any(
                        self._valuesDiffer(values[row][index], referenceValues[index], STATS[index])
                        for row in range(1, len(fits))
                    )
                ]

            columns = len(statIndexes) + 1
            self.grid.AppendCols(columns)
            self.grid.AppendRows(len(fits))

            self.grid.SetColLabelValue(0, _t("Fit"))

            for colIndex, statIndex in enumerate(statIndexes):
                stat = STATS[statIndex]
                arrow = "\u2191" if stat.direction > 0 else "\u2193"
                self.grid.SetColLabelValue(colIndex + 1, "%s %s" % (stat.label, arrow))

            for row, fit in enumerate(fits):
                label = self._fitLabel(fit)
                if row == 0:
                    label = "\u2605 %s" % label
                self.grid.SetCellValue(row, 0, label)
                self.grid.SetCellAlignment(row, 0, wx.ALIGN_LEFT, wx.ALIGN_CENTER)
                self.grid.SetCellTextColour(row, 0, self.defaultTextColor)
                self.grid.SetCellBackgroundColour(row, 0, self.labelBackground)

                for colIndex, statIndex in enumerate(statIndexes):
                    stat = STATS[statIndex]
                    col = colIndex + 1
                    refValue = referenceValues[statIndex] if referenceValues is not None else None
                    text, color = self._formatCell(
                        values[row][statIndex], refValue, stat, isReference=row == 0)
                    self.grid.SetCellValue(row, col, text)
                    self.grid.SetCellAlignment(row, col, wx.ALIGN_RIGHT, wx.ALIGN_CENTER)
                    self.grid.SetCellTextColour(row, col, color)

            if fits:
                self.grid.SetGridCursor(min(self.selectedRow, len(fits) - 1), 0)
            self.grid.SetColLabelSize(self.grid.GetDefaultRowSize() + 6)

            count = len(fits)
            hidden = len(STATS) - len(statIndexes)
            status = _t("Comparing {0} fit(s). Deltas are relative to the first row.").format(count)
            if hidden:
                status = "%s %s" % (status, _t("Hidden {0} stat(s).").format(hidden))
            self.statusLabel.SetLabel(status)
            self.referenceBtn.Enable(count > 1)
            self.removeBtn.Enable(count > 0)
            self.clearBtn.Enable(count > 0)
        finally:
            self.grid.EndBatch()
        self._autoSizeAllColumns()

    def _updatePrices(self, fits):
        if self.priceFetchPending:
            return
        items = set()
        for fit in fits:
            try:
                items.update(item for item in Fit.fitItemIter(fit) if item is not None)
            except (KeyboardInterrupt, SystemExit):
                raise
            except Exception:
                continue
        pending = [
            item for item in items
            if item.ID not in self.priceRequested and not item.price.isValid()
        ]
        if not pending:
            return

        self.priceRequested.update(item.ID for item in pending)
        self.priceFetchPending = True

        def callback(_requests):
            self.priceFetchPending = False
            try:
                if not self:
                    return
            except (KeyboardInterrupt, SystemExit):
                raise
            except Exception:
                return
            wx.CallAfter(self._refreshGrid)

        try:
            Price.getInstance().getPrices(pending, callback, fetchTimeout=30)
        except (KeyboardInterrupt, SystemExit):
            raise
        except Exception:
            self.priceFetchPending = False

    @staticmethod
    def _valuesDiffer(value, referenceValue, stat):
        if value is None or referenceValue is None:
            return value is not referenceValue
        return round(value, stat.digits) != round(referenceValue, stat.digits)

    def _widestTextWidth(self, col):
        width = 0
        header = self.grid.GetColLabelValue(col)
        if header:
            width = max(width, self.grid.GetTextExtent(header)[0])
        for row in range(self.grid.GetNumberRows()):
            text = self.grid.GetCellValue(row, col)
            if text:
                width = max(width, self.grid.GetTextExtent(text)[0])
        return width

    def _autoSizeColumn(self, col):
        if 0 <= col < self.grid.GetNumberCols():
            minWidth = 90 if col == 0 else 40
            self.grid.SetColSize(col, max(self._widestTextWidth(col) + 24, minWidth))

    def _autoSizeAllColumns(self):
        if self.grid.GetNumberCols():
            for col in range(self.grid.GetNumberCols()):
                self._autoSizeColumn(col)

    def _onGridMouseWheel(self, event):
        horizontalAxis = getattr(wx, "MOUSE_WHEEL_HORIZONTAL", -1)
        if event.ShiftDown() or event.GetWheelAxis() == horizontalAxis:
            delta = event.GetWheelDelta() or 120
            # wx reports positive rotation for scrolling up; invert it so
            # scrolling down reveals later columns.
            self._scrollGridColumns(-event.GetWheelRotation() / float(delta))
            return
        event.Skip()

    def _scrollGridColumns(self, steps):
        if self.grid.GetNumberRows() == 0:
            return
        columns = self.grid.GetNumberCols()
        if columns <= 1:
            return
        direction = 1 if steps > 0 else -1
        current = self.grid.GetFirstFullyVisibleColumn()
        widths = []
        index = current
        for _ in range(2):
            if 0 <= index < columns:
                widths.append(self.grid.GetColSize(index))
            index += direction
        pixels = sum(widths) or 120
        pixelsPerUnit = self.grid.GetScrollPixelsPerUnit()[0] or 1
        units = int(round(steps * pixels / pixelsPerUnit))
        if units == 0:
            units = direction
        x, y = self.grid.GetViewStart()
        self.grid.Scroll(max(0, x + units), y)

    def _onColAutoSize(self, event):
        self._autoSizeColumn(event.GetRowOrCol())
        event.Skip()

    def _onLabelDoubleClick(self, event):
        col = event.GetCol()
        if col >= 0:
            self._autoSizeColumn(col)
        event.Skip()

    def _onLabelRightClick(self, event):
        menu = wx.Menu()
        for index, stat in enumerate(STATS):
            item = menu.AppendCheckItem(wx.ID_ANY, stat.label)
            item.Check(index not in self.hiddenStatIndexes)
            menu.Bind(wx.EVT_MENU, lambda _event, i=index: self._toggleStat(i), item)
        menu.AppendSeparator()
        showAll = menu.Append(wx.ID_ANY, _t("Show all columns"))
        showAll.Enable(bool(self.hiddenStatIndexes))
        menu.Bind(wx.EVT_MENU, self._onShowAllStats, showAll)
        self.PopupMenu(menu)
        menu.Destroy()
        event.Skip()

    def _loadHiddenStatIndexes(self):
        hidden = set()
        saved = self.settings["hiddenColumns"] or {}
        if not isinstance(saved, dict):
            return hidden
        for index, label in saved.items():
            try:
                index = int(index)
            except (TypeError, ValueError):
                continue
            if 0 <= index < len(STATS) and STATS[index].label == label:
                hidden.add(index)
        return hidden

    def _saveHiddenStatIndexes(self):
        self.settings["hiddenColumns"] = {
            str(index): STATS[index].label
            for index in sorted(self.hiddenStatIndexes)
        }
        self.settings.save()

    def _toggleStat(self, index):
        if index in self.hiddenStatIndexes:
            self.hiddenStatIndexes.remove(index)
        else:
            self.hiddenStatIndexes.add(index)
        self._saveHiddenStatIndexes()
        self._refreshGrid()

    def _onShowAllStats(self, event):
        if self.hiddenStatIndexes:
            self.hiddenStatIndexes.clear()
            self._saveHiddenStatIndexes()
            self._refreshGrid()
        event.Skip()

    def _formatCell(self, value, referenceValue, stat, isReference=False):
        if value is None:
            return "", self.defaultTextColor
        text = self._formatValue(value, stat)
        if isReference or referenceValue is None:
            return text, self.defaultTextColor

        roundedValue = round(value, stat.digits)
        roundedReference = round(referenceValue, stat.digits)
        if roundedValue == roundedReference:
            return text, self.defaultTextColor

        difference = value - referenceValue
        arrow = "\u25B2" if difference > 0 else "\u25BC"
        differenceText = self._formatDifference(difference, stat)
        if abs(referenceValue) > 1e-12:
            percentText = "%+.1f%%" % (difference / abs(referenceValue) * 100)
        else:
            percentText = _t("n/a")
        better = difference * stat.direction > 0
        color = self.betterColor if better else self.worseColor
        return "%s  %s %s (%s)" % (text, arrow, differenceText, percentText), color

    @staticmethod
    def _formatValue(value, stat):
        if stat.digits == 0:
            return "{:,.0f}".format(value)
        if stat.digits == 1:
            return "{:,.1f}".format(value)
        return ("{:,.%df}" % stat.digits).format(value)

    @staticmethod
    def _formatDifference(value, stat):
        if stat.digits == 0:
            return "{:+,.0f}".format(value)
        if stat.digits == 1:
            return "{:+,.1f}".format(value)
        return ("{:+,.%df}" % stat.digits).format(value)

    def _onSelectCell(self, event):
        self.selectedRow = max(event.GetRow(), 0)
        event.Skip()

    def _addFit(self, fitID):
        if fitID is None:
            return
        if fitID not in self.fitIDs:
            self.fitIDs.append(fitID)
        else:
            self.selectedRow = self.fitIDs.index(fitID)
        self._refreshChoice()
        self._refreshGrid()

    def _onAdd(self, event):
        selection = self.fitChoice.GetSelection()
        if 0 <= selection < len(self.choiceFitIDs):
            self._addFit(self.choiceFitIDs[selection])
        event.Skip()

    def _onAddActive(self, event):
        self._addFit(self.mainFrame.getActiveFit())
        event.Skip()

    def _onAddAll(self, event):
        for fitID in self._openFitIDs():
            if fitID not in self.fitIDs:
                self.fitIDs.append(fitID)
        self._refreshChoice()
        self._refreshGrid()
        event.Skip()

    def _onRemove(self, event):
        row = self.selectedRow
        if 0 <= row < len(self.fitIDs):
            del self.fitIDs[row]
            self.selectedRow = min(row, max(len(self.fitIDs) - 1, 0))
        self._refreshChoice()
        self._refreshGrid()
        event.Skip()

    def _onSetReference(self, event):
        row = self.selectedRow
        if 0 < row < len(self.fitIDs):
            self.fitIDs.insert(0, self.fitIDs.pop(row))
            self.selectedRow = 0
        self._refreshGrid()
        event.Skip()

    def _onClear(self, event):
        self.fitIDs = []
        self.selectedRow = 0
        self._refreshChoice()
        self._refreshGrid()
        event.Skip()

    def _onOnlyDifferent(self, event):
        self._refreshGrid()
        event.Skip()

    def _onRefresh(self, event):
        self.priceRequested.clear()
        self._refreshChoice()
        self._refreshGrid()
        event.Skip()

    def _onFitChanged(self, event):
        if not self:
            return
        fitIDs = getattr(event, "fitIDs", None)
        if fitIDs is not None:
            relevant = set(fitIDs)
            if self.fitIDs and relevant and not relevant.intersection(self.fitIDs):
                event.Skip()
                return
        self._refreshChoice()
        self._refreshGrid()
        event.Skip()

    def _onFitRemoved(self, event):
        if not self:
            return
        fitID = getattr(event, "fitID", None)
        if fitID in self.fitIDs:
            self.fitIDs.remove(fitID)
            self.selectedRow = min(self.selectedRow, max(len(self.fitIDs) - 1, 0))
        self._refreshChoice()
        self._refreshGrid()
        event.Skip()

    def _onClose(self, event):
        try:
            self.mainFrame.Unbind(GE.FIT_CHANGED, handler=self._onFitChanged)
            self.mainFrame.Unbind(GE.FIT_RENAMED, handler=self._onFitChanged)
            self.mainFrame.Unbind(GE.FIT_REMOVED, handler=self._onFitRemoved)
        except (KeyboardInterrupt, SystemExit):
            raise
        except Exception:
            pass
        if FitStatsComparisonFrame._instance is self:
            FitStatsComparisonFrame._instance = None
        event.Skip()
