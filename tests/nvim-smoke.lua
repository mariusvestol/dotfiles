-- Check the configuration without downloading or loading any plugins.
for _, file in ipairs(vim.fn.glob("config/nvim/**/*.lua", false, true)) do
  assert(loadfile(file))
end
vim.opt.rtp:prepend(vim.fn.getcwd() .. "/config/nvim")
require("config.options")
require("config.keymaps")
require("config.undo")
require("config.file-windows").setup()
require("config.debugger").setup()
require("config.diagnostics").setup()
require("config.splits")
assert(vim.o.mouse == "nvi")
assert(vim.o.clipboard == "unnamedplus")
assert(vim.fn.exists(":Termdebug") == 2, "The native GDB debugger must be available")
assert(vim.diagnostic.config().virtual_text == false)
assert(vim.wo.statuscolumn:find("NvimDiagnosticClick", 1, true))

local function toggle_split()
  vim.api.nvim_feedkeys(vim.api.nvim_replace_termcodes("<C-d>", true, false, true), "xt", false)
end
toggle_split()
assert(#vim.api.nvim_tabpage_list_wins(0) == 2, "Ctrl+D must create a second file pane")
vim.api.nvim_buf_set_lines(0, 0, -1, false, { "unsaved text" })
toggle_split()
assert(#vim.api.nvim_tabpage_list_wins(0) == 1, "Ctrl+D must close the active file pane")
assert(vim.api.nvim_get_current_line() == "unsaved text", "Closing a pane must preserve unsaved text")
assert(vim.v.errmsg == "", vim.v.errmsg)
print("Neovim configuration and split behaviour: OK")
