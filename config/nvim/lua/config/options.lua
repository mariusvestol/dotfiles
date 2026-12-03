-- Let mouse clicks place the cursor in Neovim.
vim.opt.mouse = "nvi"

-- Use the system clipboard for the default register.
vim.opt.clipboard = "unnamedplus"

-- Shift+arrow keys select text; typing replaces the selection.
vim.opt.keymodel = { "startsel", "stopsel" }
vim.opt.selectmode = "key"
vim.opt.selection = "exclusive"
