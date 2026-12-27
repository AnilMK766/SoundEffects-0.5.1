import os
import re
import shutil
import tempfile
import winsound
import zipfile

import config
import globalVars
import gui
import wx
from gui import guiHelper, nvdaControls
from wx.lib import scrolledpanel
from gui.settingsDialogs import SettingsPanel

ADDON_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
DEFAULT_DIR = os.path.join(ADDON_DIR, "themes", "Default 1")
# Kept in the NVDA config folder so add-on updates do not delete user themes.
USER_DIR = os.path.join(globalVars.appArgs.configPath, "soundEffectsThemes")

SOUNDS = [
	("normal", "Normal typing"), ("space", "Space"), ("enter", "Enter"),
	("dot", "Dot"), ("comma", "Comma"), ("slash", "Slash"),
	("symbol", "Other symbol"), ("shift_symbol", "Symbol with Shift"), ("tab", "Tab"),
	("arrow_updown", "Arrow up and down"), ("arrow_leftright", "Arrow left and right"),
	("icon_click", "Mouse click"), ("nav_button", "Button"), ("nav_list", "List"),
	("nav_edit", "Edit box"), ("nav_checkbox", "Check box"), ("nav_link", "Link"),
	("nav_menu", "Menu"), ("nav_combobox", "Combo box"), ("nav_heading", "Heading"),
	("nav_radio", "Radio button"), ("nav_tab", "Tab control"), ("nav_tree", "Tree view"),
	("nav_table", "Table"), ("nav_slider", "Slider"), ("nav_checked", "Check box, checked"),
	("nav_unchecked", "Check box, not checked"), ("nav_window", "Window"), ("empty", "No focused control"), ("nvda_start", "NVDA start (optional)"), ("nvda_exit", "NVDA exit (optional)"), ("combo", "Shortcut keys"),
]
SOUNDS += [
	("number", "Number"),
	("backspace", "Backspace"),
	("delete", "Delete"),
	("escape", "Escape"),
	("home_end", "Home and End"),
	("page", "Page up and Page down"),
	("function_key", "Function keys"),
	("windows_key", "Windows key"),
	("apps_key", "Applications key"),
	("copy", "Copy"),
	("cut", "Cut"),
	("paste", "Paste"),
	("undo", "Undo"),
	("redo", "Redo"),
	("save", "Save"),
	("select_all", "Select all"),
	("find", "Find"),
	("popup_dialog", "Popup dialog box"),
	("full_dialog", "Full dialog box"),
	("loading", "Loading progress"),
	("alert", "Alert"),
	("grave", "Symbol grave"),
	("minus", "Symbol minus"),
	("equals", "Symbol equals"),
	("left_bracket", "Symbol left bracket"),
	("right_bracket", "Symbol right bracket"),
	("backslash", "Symbol backslash"),
	("semicolon", "Symbol semicolon"),
	("apostrophe", "Symbol apostrophe"),
	("tilde", "Symbol with Shift tilde"),
	("exclamation", "Symbol with Shift exclamation"),
	("at", "Symbol with Shift at"),
	("hash", "Symbol with Shift hash"),
	("dollar", "Symbol with Shift dollar"),
	("percent", "Symbol with Shift percent"),
	("caret", "Symbol with Shift caret"),
	("ampersand", "Symbol with Shift ampersand"),
	("star", "Symbol with Shift star"),
	("left_paren", "Symbol with Shift left paren"),
	("right_paren", "Symbol with Shift right paren"),
	("underscore", "Symbol with Shift underscore"),
	("plus", "Symbol with Shift plus"),
	("left_brace", "Symbol with Shift left brace"),
	("right_brace", "Symbol with Shift right brace"),
	("pipe", "Symbol with Shift pipe"),
	("colon", "Symbol with Shift colon"),
	("quote", "Symbol with Shift quote"),
	("less", "Symbol with Shift less"),
	("greater", "Symbol with Shift greater"),
	("question", "Symbol with Shift question"),
]


BUNDLED_DIR = os.path.join(ADDON_DIR, "themes")


BUILT_IN = ("Default 1", "Default 2", "Default 3", "Default 4", "Default 5")


def isBuiltIn(name):
	return name in BUILT_IN or name == "Default"


def sameSound(first, second):
	if not first or not second:
		return False
	try:
		with open(first, "rb") as f1, open(second, "rb") as f2:
			return f1.read() == f2.read()
	except Exception:
		return False


def playFile(path):
	try:
		winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
	except Exception:
		pass


def themePath(name):
	if name == "Default":
		name = "Default 1"  # name used by older versions
	# The user's own copy wins over a theme that came inside the add-on.
	own = os.path.join(USER_DIR, name)
	return own if os.path.isdir(own) else os.path.join(BUNDLED_DIR, name)


def adoptBundledThemes():
	"""Copy extra themes that came inside the add-on file into the user's folder, once."""
	builtIn = set(BUILT_IN)
	if not os.path.isdir(BUNDLED_DIR):
		return
	for name in os.listdir(BUNDLED_DIR):
		src = os.path.join(BUNDLED_DIR, name)
		dest = os.path.join(USER_DIR, name)
		if name in builtIn or not os.path.isdir(src) or os.path.exists(dest):
			continue
		try:
			shutil.copytree(src, dest)
		except Exception:
			pass


def listThemes():
	names = set()
	for root in (BUNDLED_DIR, USER_DIR):
		if os.path.isdir(root):
			names.update(n for n in os.listdir(root) if os.path.isdir(os.path.join(root, n)))
	names -= set(BUILT_IN)
	return list(BUILT_IN) + sorted(names)


def buildAddon(target):
	"""Pack this add-on together with every theme into one installable file."""
	with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
		for folder, dirs, files in os.walk(ADDON_DIR):
			dirs[:] = [d for d in dirs if d != "__pycache__" and not (folder == ADDON_DIR and d == "themes")]
			for f in files:
				full = os.path.join(folder, f)
				z.write(full, os.path.relpath(full, ADDON_DIR))
		for name in listThemes():
			for key, label in SOUNDS:
				path = os.path.join(themePath(name), key + ".wav")
				if os.path.isfile(path):
					z.write(path, "/".join(("themes", name, key + ".wav")))


def cleanName(name):
	name = re.sub(r'[\\/:*?"<>|.]', "", name).strip()
	return "" if name.lower() == "default" else name


class CreateThemeDialog(wx.Dialog):
	"""One by one: pick a WAV file for each sound. Also used by Edit, with the theme's current files."""

	def __init__(self, parent, existing=None, editName=None):
		super().__init__(parent, title="Edit sound theme" if editName else "Create new sound theme")
		self.files = dict(existing or {})
		self.editName = editName
		self.themeName = None
		sizer = wx.BoxSizer(wx.VERTICAL)
		self.buttons = {}
		area = scrolledpanel.ScrolledPanel(self, size=(640, 420))
		grid = wx.GridSizer(cols=2, vgap=4, hgap=4)
		for key, label in SOUNDS:
			have = os.path.basename(self.files[key]) if key in self.files else "Default"
			button = wx.Button(area, label="%s: %s. Browse..." % (label, have))
			button.Bind(wx.EVT_BUTTON, lambda e, k=key, t=label: self.browse(k, t))
			self.buttons[key] = button
			grid.Add(button, 0, wx.EXPAND)
		area.SetSizer(grid)
		area.SetupScrolling(scroll_x=False)
		sizer.Add(area, 1, wx.EXPAND | wx.ALL, 10)
		row = wx.BoxSizer(wx.HORIZONTAL)
		importButton = wx.Button(self, label="&Import now")
		importButton.Bind(wx.EVT_BUTTON, self.importNow)
		row.Add(importButton)
		row.Add(wx.Button(self, wx.ID_CANCEL, label="&Cancel"))
		sizer.Add(row, 0, wx.ALL, 10)
		self.SetSizerAndFit(sizer)

	def browse(self, key, label):
		with wx.FileDialog(self, "Choose a WAV file", wildcard="WAV files (*.wav)|*.wav",
				style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as dlg:
			if dlg.ShowModal() == wx.ID_OK:
				self.files[key] = dlg.GetPath()
				self.buttons[key].SetLabel("%s: %s. Browse..." % (label, dlg.GetFilename()))

	def importNow(self, evt):
		if self.editName:
			name = self.editName
		else:
			with wx.TextEntryDialog(self, "Enter a name for the sound theme:", "Theme name") as dlg:
				if dlg.ShowModal() != wx.ID_OK:
					return
				name = cleanName(dlg.GetValue())
			if not name or name in listThemes():
				gui.messageBox("Please enter a new, different name.", "Sound Effects")
				return
		busy = wx.BusyInfo("Importing, please wait...")
		try:
			saveFiles(name, self.files)
		finally:
			del busy
		self.themeName = name
		self.EndModal(wx.ID_OK)


def saveFiles(name, files):
	"""Copy the chosen WAV files into the theme folder. A file already inside it is left alone."""
	if isBuiltIn(name):
		raise ValueError("A default sound theme can not be changed.")
	dest = os.path.join(USER_DIR, name)
	os.makedirs(dest, exist_ok=True)
	for key, path in files.items():
		target = os.path.join(dest, key + ".wav")
		if os.path.abspath(path) != os.path.abspath(target):
			shutil.copyfile(path, target)


def currentFiles(name):
	found = {}
	for key, label in SOUNDS:
		path = os.path.join(themePath(name), key + ".wav")
		if os.path.isfile(path):
			found[key] = path
	return found


class HowDialog(wx.Dialog):
	"""Asks how the sounds should be imported: one by one, or all together from a zip."""

	def __init__(self, parent):
		super().__init__(parent, title="Create new sound theme")
		sizer = wx.BoxSizer(wx.VERTICAL)
		sizer.Add(wx.StaticText(self, label="How do you want to import the sounds?"), 0, wx.ALL, 10)
		self.oneByOne = wx.CheckBox(self, label="&One by one")
		self.fromZip = wx.CheckBox(self, label="From a &zip file")
		self.oneByOne.SetValue(True)
		# the two boxes behave like a choice: ticking one clears the other
		self.oneByOne.Bind(wx.EVT_CHECKBOX, lambda e: self.fromZip.SetValue(not self.oneByOne.GetValue()))
		self.fromZip.Bind(wx.EVT_CHECKBOX, lambda e: self.oneByOne.SetValue(not self.fromZip.GetValue()))
		sizer.Add(self.oneByOne, 0, wx.ALL, 5)
		sizer.Add(self.fromZip, 0, wx.ALL, 5)
		sizer.Add(self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALL, 10)
		self.SetSizerAndFit(sizer)


class ZipAssignDialog(wx.Dialog):
	"""All sounds of a zip in a tree. Arrow keys play them. A sound is given to a place with a check box."""

	def __init__(self, parent, tmpDir, wavNames, existing=None, title="Assign sounds from zip"):
		super().__init__(parent, title=title, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
		self.tmpDir = tmpDir
		self.assigned = dict(existing or {})  # place key -> full path of a wav file
		self.themeName = None
		sizer = wx.BoxSizer(wx.VERTICAL)
		sizer.Add(wx.StaticText(self, label="&Sounds in the zip. Use the arrow keys to play them:"), 0, wx.ALL, 8)
		self.tree = wx.TreeCtrl(self, style=wx.TR_HIDE_ROOT | wx.TR_HAS_BUTTONS | wx.TR_SINGLE, size=(420, 220))
		self.tree.SetName("Sounds")
		root = self.tree.AddRoot("Sounds")
		self.items = {}
		for name in wavNames:
			item = self.tree.AppendItem(root, name)
			self.tree.SetItemData(item, os.path.join(tmpDir, name))
		sizer.Add(self.tree, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
		sizer.Add(wx.StaticText(self, label="Where do you want to put this sound? &Tick the places:"), 0, wx.ALL, 8)
		self.places = nvdaControls.CustomCheckListBox(self, choices=[label for key, label in SOUNDS], size=(420, 200))
		self.places.SetName("Where do you want to put this sound")
		# tab order: tree, then the places, then OK and Cancel
		self.places.MoveAfterInTabOrder(self.tree)
		sizer.Add(self.places, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
		sizer.Add(self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALL, 10)
		self.SetSizerAndFit(sizer)
		self.tree.Bind(wx.EVT_TREE_SEL_CHANGED, self.onSelect)
		self.places.Bind(wx.EVT_CHECKLISTBOX, self.onTick)
		self.Bind(wx.EVT_BUTTON, self.onOk, id=wx.ID_OK)
		first = self.tree.GetFirstVisibleItem() if wavNames else None
		if first and first.IsOk():
			self.tree.SelectItem(first)

	def currentPath(self):
		item = self.tree.GetSelection()
		return self.tree.GetItemData(item) if item and item.IsOk() else None

	def onSelect(self, evt):
		path = self.currentPath()
		if path:
			playFile(path)
			# show which places already use this exact sound, so the ticks are right
			for index, (key, label) in enumerate(SOUNDS):
				self.places.Check(index, sameSound(self.assigned.get(key), path))
		evt.Skip()

	def onTick(self, evt):
		path = self.currentPath()
		if not path:
			return
		index = evt.GetInt()
		key = SOUNDS[index][0]
		if self.places.IsChecked(index):
			self.assigned[key] = path
		elif sameSound(self.assigned.get(key), path):
			del self.assigned[key]

	def onOk(self, evt):
		self.EndModal(wx.ID_OK)


def createFromZip(parent):
	"""Returns the name of the new theme, or None."""
	with wx.FileDialog(parent, "Choose a zip with sounds", wildcard="Zip files (*.zip)|*.zip",
			style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as dlg:
		if dlg.ShowModal() != wx.ID_OK:
			return None
		zipPath = dlg.GetPath()
	tmp = tempfile.mkdtemp(prefix="soundEffects")
	try:
		names = []
		with zipfile.ZipFile(zipPath) as z:
			for member in z.namelist():
				base = os.path.basename(member)
				if base.lower().endswith(".wav") and ".." not in member:
					with open(os.path.join(tmp, base), "wb") as out:
						out.write(z.read(member))
					names.append(base)
		if not names:
			gui.messageBox("This zip has no WAV files.", "Sound Effects")
			return None
		with ZipAssignDialog(parent, tmp, sorted(set(names))) as dlg:
			if dlg.ShowModal() != wx.ID_OK:
				return None
			files = dict(dlg.assigned)
		with wx.TextEntryDialog(parent, "Enter a name for the sound theme:", "Theme name") as dlg:
			if dlg.ShowModal() != wx.ID_OK:
				return None
			name = cleanName(dlg.GetValue())
		if not name or name in listThemes():
			gui.messageBox("Please enter a new, different name.", "Sound Effects")
			return None
		busy = wx.BusyInfo("Importing, please wait...")
		try:
			saveFiles(name, files)
		finally:
			del busy
		return name
	finally:
		shutil.rmtree(tmp, ignore_errors=True)


def askRename(parent, name):
	"""After an edit: offer a new name. Returns the final name of the theme."""
	answer = gui.messageBox(
		"Do you want to edit the name of the sound theme? If yes, please type the new name in the next dialog.",
		"Sound Effects", wx.YES_NO | wx.ICON_QUESTION)
	if answer != wx.YES:
		return name
	while True:
		with wx.TextEntryDialog(parent, "Please type the new name of the sound theme:", "Theme name", name) as dlg:
			if dlg.ShowModal() != wx.ID_OK:
				return name
			new = cleanName(dlg.GetValue())
		if new == name:
			return name
		if not new or new in listThemes():
			gui.messageBox("Please enter a new, different name.", "Sound Effects")
			continue
		os.rename(os.path.join(USER_DIR, name), os.path.join(USER_DIR, new))
		return new


class EditChoiceDialog(wx.Dialog):
	"""Edit a custom theme: two choices as radio buttons, fully usable by keyboard."""

	def __init__(self, parent, themeName):
		super().__init__(parent, title="Edit sound theme: %s" % themeName)
		sizer = wx.BoxSizer(wx.VERTICAL)
		sizer.Add(wx.StaticText(self, label="What do you want to do?"), 0, wx.ALL, 10)
		self.current = wx.RadioButton(self, label="&Edit current sound theme", style=wx.RB_GROUP)
		self.more = wx.RadioButton(self, label="&Import some more sounds")
		sizer.Add(self.current, 0, wx.ALL, 5)
		sizer.Add(self.more, 0, wx.ALL, 5)
		sizer.Add(self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALL, 10)
		self.SetSizerAndFit(sizer)
		self.current.SetFocus()

	def mode(self):
		return "current" if self.current.GetValue() else "more"


class PlacePickerDialog(wx.Dialog):
	"""Pick the place that needs a new sound, such as Space or Tab."""

	def __init__(self, parent, themeName):
		super().__init__(parent, title="Import some more sounds: %s" % themeName)
		sizer = wx.BoxSizer(wx.VERTICAL)
		sizer.Add(wx.StaticText(self, label="&What do you want to put a new sound on?"), 0, wx.ALL, 10)
		self.list = wx.ListBox(self, choices=[label for key, label in SOUNDS], size=(360, 260))
		self.list.SetName("What do you want to put a new sound on")
		self.list.SetSelection(0)
		sizer.Add(self.list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
		buttons = self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL)
		sizer.Add(buttons, 0, wx.ALL, 10)
		self.SetSizerAndFit(sizer)
		self.FindWindowById(wx.ID_OK).SetLabel("&Choose a sound file...")
		self.FindWindowById(wx.ID_CANCEL).SetLabel("&Done")
		self.list.Bind(wx.EVT_LISTBOX_DCLICK, lambda e: self.EndModal(wx.ID_OK))
		self.list.SetFocus()

	def chosenKey(self):
		return SOUNDS[self.list.GetSelection()][0]


class SoundEffectsPanel(SettingsPanel):
	title = "Sound Effects"

	def makeSettings(self, sizer):
		helper = guiHelper.BoxSizerHelper(self, sizer=sizer)
		conf = config.conf["soundEffects"]
		self.enabled = helper.addItem(wx.CheckBox(self, label="&Enable sound effects"))
		self.enabled.SetValue(conf["enabled"])
		self.startExit = helper.addItem(wx.CheckBox(self, label="Play custom s&tart and exit sounds for NVDA"))
		self.startExit.SetValue(conf["startExitSounds"])
		self.theme = helper.addLabeledControl("&Select sound theme:", wx.Choice, choices=listThemes())
		self.refresh(conf["theme"])
		self.soundKeys = [key for key, label in SOUNDS if key != "nav_checkbox"]
		self.soundList = helper.addLabeledControl("S&ounds to play (checked sounds play):",
			nvdaControls.CustomCheckListBox, choices=[dict(SOUNDS)[key] for key in self.soundKeys])
		off = conf["disabled"].split(",")
		self.soundList.SetCheckedItems([n for n, key in enumerate(self.soundKeys) if key not in off])
		self.soundList.SetSelection(0)
		self.volume = helper.addLabeledControl("&Volume:", wx.Slider, value=conf["volume"], minValue=0, maxValue=100)
		self.createButton = helper.addItem(wx.Button(self, label="&Create new theme..."))
		self.createButton.Bind(wx.EVT_BUTTON, self.create)
		self.editButton = helper.addItem(wx.Button(self, label="E&dit theme..."))
		self.editButton.Bind(wx.EVT_BUTTON, self.edit)
		self.theme.Bind(wx.EVT_CHOICE, lambda e: self.updateEdit())
		for label, handler in (
				("E&xport theme...", self.export), ("&Import theme from zip...", self.importZip),
				("S&hare add-on with all themes...", self.share),
				("Hel&p", self.showHelp)):
			button = helper.addItem(wx.Button(self, label=label))
			button.Bind(wx.EVT_BUTTON, handler)

	def refresh(self, selected):
		themes = listThemes()
		self.theme.Set(themes)
		self.theme.SetSelection(themes.index(selected) if selected in themes else 0)  # an unknown name selects Default 1
		self.updateEdit()

	def updateEdit(self):
		# The Edit button stays visible for every theme. A built-in theme answers with a message instead.
		pass

	def create(self, evt):
		with HowDialog(self) as how:
			if how.ShowModal() != wx.ID_OK:
				return
			useZip = how.fromZip.GetValue()
		if useZip:
			name = createFromZip(self)
			if name:
				self.refresh(name)
			return
		with CreateThemeDialog(self) as dlg:
			if dlg.ShowModal() == wx.ID_OK:
				self.refresh(dlg.themeName)

	def edit(self, evt):
		name = self.theme.GetStringSelection()
		if isBuiltIn(name):
			gui.messageBox(
				"You can not edit this theme because it is a default sound theme. "
				"You have to create a new custom sound theme.",
				"Sound Effects", wx.OK | wx.ICON_ERROR)
			return
		with EditChoiceDialog(self, name) as dlg:
			if dlg.ShowModal() != wx.ID_OK:
				return
			mode = dlg.mode()
		if mode == "current":
			self.editCurrent()
		else:
			self.importMore()

	def editCurrent(self):
		"""Put the sounds this theme already has into other places."""
		name = self.theme.GetStringSelection()
		tmp = tempfile.mkdtemp(prefix="soundEffects")
		try:
			existing = {}
			names = []
			seen = {}
			for key, path in currentFiles(name).items():
				label = dict(SOUNDS)[key]
				copy = os.path.join(tmp, "%s.wav" % label)
				shutil.copyfile(path, copy)
				existing[key] = copy
				names.append("%s.wav" % label)
			if not names:
				gui.messageBox("This theme has no sounds yet.", "Sound Effects")
				return
			with ZipAssignDialog(self, tmp, sorted(names), existing, "Edit current sound theme") as dlg:
				if dlg.ShowModal() != wx.ID_OK:
					return
				files = dict(dlg.assigned)
			saveFiles(name, files)
		finally:
			shutil.rmtree(tmp, ignore_errors=True)
		gui.messageBox("The sounds were put successfully.", "Sound Effects")
		self.refresh(askRename(self, name))

	def importMore(self):
		"""Choose a place, then a WAV file for it. Repeat until Close."""
		name = self.theme.GetStringSelection()
		while True:
			with PlacePickerDialog(self, name) as dlg:
				if dlg.ShowModal() != wx.ID_OK:
					break
				key = dlg.chosenKey()
			label = dict(SOUNDS)[key]
			with wx.FileDialog(self, "Choose a WAV file for %s" % label, wildcard="WAV files (*.wav)|*.wav",
					style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as fd:
				if fd.ShowModal() != wx.ID_OK:
					continue
				path = fd.GetPath()
			try:
				saveFiles(name, {key: path})
			except Exception as e:
				gui.messageBox(str(e), "Sound Effects")
				continue
			gui.messageBox("The sound was put successfully on %s." % label, "Sound Effects")
		self.refresh(askRename(self, name))

	def export(self, evt):
		name = self.theme.GetStringSelection()
		with wx.FileDialog(self, "Save theme", defaultFile=name + ".zip", wildcard="Zip files (*.zip)|*.zip",
				style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as dlg:
			if dlg.ShowModal() != wx.ID_OK:
				return
			with zipfile.ZipFile(dlg.GetPath(), "w") as z:
				for key, label in SOUNDS:
					path = os.path.join(themePath(name), key + ".wav")
					if os.path.isfile(path):
						z.write(path, key + ".wav")
		gui.messageBox("Theme exported.", "Sound Effects")

	def importZip(self, evt):
		with wx.FileDialog(self, "Choose a theme zip", wildcard="Zip files (*.zip)|*.zip",
				style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as dlg:
			if dlg.ShowModal() != wx.ID_OK:
				return
			path = dlg.GetPath()
		name = cleanName(os.path.splitext(os.path.basename(path))[0])
		if not name or name in listThemes():
			gui.messageBox("A theme with this name exists, or the name is not allowed. Rename the zip.", "Sound Effects")
			return
		wanted = {key + ".wav" for key, label in SOUNDS}
		try:
			with zipfile.ZipFile(path) as z:
				os.makedirs(os.path.join(USER_DIR, name))
				for member in wanted.intersection(z.namelist()):
					z.extract(member, os.path.join(USER_DIR, name))
		except Exception as e:
			gui.messageBox(str(e), "Sound Effects")
			return
		self.refresh(name)

	def share(self, evt):
		with wx.FileDialog(self, "Save add-on", defaultFile="SoundEffects-with-my-themes.nvda-addon", defaultDir=os.path.expanduser("~\\Documents"),
				wildcard="NVDA add-on (*.nvda-addon)|*.nvda-addon", style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as dlg:
			if dlg.ShowModal() != wx.ID_OK:
				return
			try:
				buildAddon(dlg.GetPath())
			except Exception as e:
				gui.messageBox(str(e), "Sound Effects")
				return
		gui.messageBox("Add-on saved with all themes. Send this file to share it.", "Sound Effects")

	def showHelp(self, evt):
		try:
			os.startfile(os.path.join(ADDON_DIR, "doc", "en", "readme.html"))
		except Exception as e:
			gui.messageBox(str(e), "Sound Effects")

	def onSave(self):
		conf = config.conf["soundEffects"]
		conf["enabled"] = self.enabled.GetValue()
		conf["startExitSounds"] = self.startExit.GetValue()
		conf["theme"] = self.theme.GetStringSelection()
		conf["volume"] = self.volume.GetValue()
		conf["disabled"] = ",".join(
			key for n, key in enumerate(self.soundKeys) if not self.soundList.IsChecked(n))
