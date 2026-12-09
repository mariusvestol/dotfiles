vim.g.mapleader = " "
vim.g.maplocalleader = " "

require("config.options")
require("config.keymaps")
require("config.undo")
require("config.file-windows").setup()
require("config.debugger").setup()
require("config.diagnostics").setup()
require("config.splits")
require("config.lazy")
