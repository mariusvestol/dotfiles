-- Save with Ctrl+S without leaving the current editing mode.
vim.keymap.set({ "n", "i", "v" }, "<C-s>", "<Cmd>write<CR>", { desc = "Save file" })

-- Quit Neovim and discard unsaved changes.
vim.keymap.set({ "n", "i", "v" }, "<C-c>", "<Cmd>qall!<CR>", { desc = "Quit Neovim without saving" })

-- Undo in insert mode and continue typing.
vim.keymap.set("i", "<C-z>", "<C-o>u", { desc = "Undo" })
