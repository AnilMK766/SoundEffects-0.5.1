import array
import ctypes
import os
import queue
import tempfile
import threading
import time
import wave
import winsound

import api
import config
import controlTypes
import globalPluginHandler
import inputCore
import keyboardHandler
import wx
from gui.settingsDialogs import NVDASettingsDialog

from .settings import SoundEffectsPanel, themePath, DEFAULT_DIR, adoptBundledThemes

config.conf.spec["soundEffects"] = {
	"enabled": "boolean(default=True)",
	"theme": "string(default='Default 1')",
	"volume": "integer(default=100, min=0, max=100)",
	"startExitSounds": "boolean(default=True)",
	"disabled": "string(default='')",
}

ROLES = {
	"BUTTON": "nav_button", "TOGGLEBUTTON": "nav_button", "SPLITBUTTON": "nav_button",
	"LIST": "nav_list", "LISTITEM": "nav_list",
	"EDITABLETEXT": "nav_edit", "PASSWORDEDIT": "nav_edit", "TERMINAL": "nav_edit", "DOCUMENT": "nav_edit",
	"CHECKBOX": "nav_checkbox", "LINK": "nav_link",
	"MENUITEM": "nav_menu", "MENUBAR": "nav_menu", "POPUPMENU": "nav_menu",
	"COMBOBOX": "nav_combobox", "HEADING": "nav_heading", "RADIOBUTTON": "nav_radio",
	"TAB": "nav_tab", "TABCONTROL": "nav_tab",
	"TREEVIEW": "nav_tree", "TREEVIEWITEM": "nav_tree",
	"TABLE": "nav_table", "TABLECELL": "nav_table", "TABLEROW": "nav_table",
	"SLIDER": "nav_slider", "SPINBUTTON": "nav_slider",
}
ROLE_SOUNDS = {
	getattr(controlTypes.Role, role): name
	for role, name in ROLES.items() if hasattr(controlTypes.Role, role)
}

SYMBOLS = {
	"`": "grave", "-": "minus", "=": "equals", "[": "left_bracket", "]": "right_bracket",
	"\\": "backslash", ";": "semicolon", "'": "apostrophe", ",": "comma", ".": "dot", "/": "slash",
}
SHIFTED = {
	"`": "tilde", "1": "exclamation", "2": "at", "3": "hash", "4": "dollar", "5": "percent",
	"6": "caret", "7": "ampersand", "8": "star", "9": "left_paren", "0": "right_paren",
	"-": "underscore", "=": "plus", "[": "left_brace", "]": "right_brace", "\\": "pipe",
	";": "colon", "'": "quote", ",": "less", ".": "greater", "/": "question",
}
CTRL_ACTIONS = {"c": "copy", "x": "cut", "v": "paste", "z": "undo", "y": "redo",
	"s": "save", "a": "select_all", "f": "find"}
NAMED_KEYS = {
	"space": "space", "tab": "tab", "enter": "enter", "numpadenter": "enter",
	"uparrow": "arrow_updown", "downarrow": "arrow_updown",
	"leftarrow": "arrow_leftright", "rightarrow": "arrow_leftright",
	"backspace": "backspace", "delete": "delete", "escape": "escape",
	"home": "home_end", "end": "home_end", "pageup": "page", "pagedown": "page",
	"applications": "apps_key", "numpaddecimal": "dot", "numpaddivide": "slash",
	"numpadmultiply": "star", "numpadminus": "minus", "numpadplus": "plus",
}
# Only these keys may play the "no focused control" sound. Typing keys never do.
MOVE_KEYS = {"tab", "enter", "arrow_updown", "arrow_leftright"}

VOLUME_CACHE = {}
QUEUE = queue.Queue()
holdUntil = 0.0


def scaled(path, volume):
	if volume >= 100:
		return path
	key = (path, volume, os.path.getmtime(path))
	if key not in VOLUME_CACHE:
		with wave.open(path, "rb") as src:
			params = src.getparams()
			data = src.readframes(params.nframes)
		if params.sampwidth != 2:
			return path
		samples = array.array("h", (s * volume // 100 for s in array.array("h", data)))
		fd, out = tempfile.mkstemp(suffix=".wav")
		os.close(fd)
		with wave.open(out, "wb") as dst:
			dst.setparams(params)
			dst.writeframes(samples.tobytes())
		VOLUME_CACHE[key] = out
	return VOLUME_CACHE[key]


def findSound(theme, name):
	# the theme's own sound, then its general symbol sound, then Default 1
	fallback = None
	if name in SHIFTED.values():
		fallback = "shift_symbol"
	elif name in SYMBOLS.values():
		fallback = "symbol"
	for folder, sound in ((themePath(theme), name), (themePath(theme), fallback), (DEFAULT_DIR, name)):
		if sound:
			path = os.path.join(folder, sound + ".wav")
			if os.path.isfile(path):
				return path
	return None


def playNow(name, wait=False):
	try:
		conf = config.conf["soundEffects"]
		if not conf["enabled"] or name in conf["disabled"].split(","):
			return
		path = findSound(conf["theme"], name)
		if path:
			flags = winsound.SND_FILENAME | winsound.SND_NODEFAULT
			winsound.PlaySound(scaled(path, conf["volume"]), flags if wait else flags | winsound.SND_ASYNC)
	except Exception:
		pass


def worker():
	# All file and audio work happens here, so NVDA's own threads never wait for a sound.
	while True:
		name = QUEUE.get()
		# if keys arrived faster than they could be played, keep only the newest
		while name is not None and not QUEUE.empty():
			name = QUEUE.get()
		if name is None:
			return
		playNow(name)


def play(name):
	if time.monotonic() >= holdUntil:
		QUEUE.put(name)


def down(vk):
	return bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000)


def nameForKey(gesture):
	key = (gesture.mainKeyName or "").lower()
	if key in ("leftwindows", "rightwindows"):
		return "windows_key"
	if gesture.isModifier:
		return None
	mods = " ".join(gesture.modifierNames).lower()
	ctrl, alt, win = "control" in mods, "alt" in mods, "windows" in mods
	if ctrl and not alt and not win and key in CTRL_ACTIONS:
		return CTRL_ACTIONS[key]
	if ctrl or alt or win or "nvda" in mods:
		return "combo"
	shift = "shift" in mods
	if shift and key in SHIFTED:
		return SHIFTED[key]
	if key in NAMED_KEYS:
		return NAMED_KEYS[key]
	if key in SYMBOLS:
		return SYMBOLS[key]
	if key.isdigit() or (key.startswith("numpad") and key[6:].isdigit()):
		return "number"
	if len(key) == 1:
		return "normal" if key.isalpha() else ("shift_symbol" if shift else "symbol")
	if key.startswith("f") and key[1:].isdigit():
		return "function_key"
	return None


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
	def __init__(self):
		global holdUntil
		super().__init__()
		NVDASettingsDialog.categoryClasses.append(SoundEffectsPanel)
		adoptBundledThemes()
		self.exitPlayed = False
		self.lastProgress = 0.0
		# Start sound first, directly, and keep other sounds from cutting it off.
		if config.conf["soundEffects"]["startExitSounds"]:
			playNow("nvda_start")
			holdUntil = time.monotonic() + 1.2
		self.worker = threading.Thread(target=worker, daemon=True)
		self.worker.start()
		self.stopMouse = threading.Event()
		threading.Thread(target=self.watchMouse, daemon=True).start()
		inputCore.decide_executeGesture.register(self.onGesture)
		app = wx.GetApp()
		app.Bind(wx.EVT_QUERY_END_SESSION, self.onShutdown)

	def onShutdown(self, evt):
		self.playExit()
		evt.Skip()

	def playExit(self):
		if not self.exitPlayed and config.conf["soundEffects"]["startExitSounds"]:
			self.exitPlayed = True
			playNow("nvda_exit", wait=True)

	def terminate(self):
		self.stopMouse.set()
		QUEUE.put(None)
		self.worker.join(0.5)
		try:
			inputCore.decide_executeGesture.unregister(self.onGesture)
			wx.GetApp().Unbind(wx.EVT_QUERY_END_SESSION, handler=self.onShutdown)
			NVDASettingsDialog.categoryClasses.remove(SoundEffectsPanel)
		finally:
			self.playExit()
			super().terminate()

	def onGesture(self, gesture):
		# Always return True so NVDA handles the key as usual.
		try:
			if isinstance(gesture, keyboardHandler.KeyboardInputGesture):
				name = nameForKey(gesture)
				if name in MOVE_KEYS and api.getFocusObject().role in (
						controlTypes.Role.WINDOW, controlTypes.Role.PANE, controlTypes.Role.UNKNOWN):
					name = "empty"
				if name:
					play(name)
		except Exception:
			pass
		return True

	def watchMouse(self):
		wasDown = False
		while not self.stopMouse.wait(0.03):
			isDown = down(1)
			if isDown and not wasDown:
				play("icon_click")
			wasDown = isDown

	def event_gainFocus(self, obj, nextHandler):
		# NVDA reports the control first; the sound is only queued.
		nextHandler()
		try:
			name = ROLE_SOUNDS.get(obj.role)
			if name == "nav_checkbox":
				name = "nav_checked" if controlTypes.State.CHECKED in obj.states else "nav_unchecked"
			if name:
				play(name)
		except Exception:
			pass

	def event_foreground(self, obj, nextHandler):
		nextHandler()
		try:
			if obj.role == controlTypes.Role.DIALOG:
				size = obj.location
				small = size and size.width < 650 and size.height < 400
				play("popup_dialog" if small else "full_dialog")
			else:
				play("nav_window")
		except Exception:
			pass

	def event_alert(self, obj, nextHandler):
		play("alert")
		nextHandler()

	def event_valueChange(self, obj, nextHandler):
		try:
			if obj.role == controlTypes.Role.PROGRESSBAR and time.monotonic() - self.lastProgress > 1.5:
				self.lastProgress = time.monotonic()
				play("loading")
		except Exception:
			pass
		nextHandler()
