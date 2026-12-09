local function toggle_tree()
  local api = require("nvim-tree.api")
  if api.tree.is_visible() then
    api.tree.close()
  else
    vim.cmd("stopinsert")
    api.tree.open({ find_file = true })
  end
end

return {
  {
    "nvim-tree/nvim-tree.lua",
    tag = "compat-nvim-0.9",
    pin = true,
    lazy = false,
    init = function()
      vim.g.loaded_netrw = 1
      vim.g.loaded_netrwPlugin = 1
    end,
    keys = {
      { "<C-e>", toggle_tree, mode = { "n", "i" }, desc = "Toggle file explorer" },
      { "<leader>e", "<Cmd>NvimTreeFindFile<CR>", desc = "Focus file explorer" },
    },
    config = function()
      local api = require("nvim-tree.api")
      require("nvim-tree").setup({
        hijack_netrw = false, -- netrw is already disabled above.
        sync_root_with_cwd = true,
        view = { side = "left", width = 32, signcolumn = "no" },
        update_focused_file = { enable = true },
        actions = { open_file = { window_picker = { enable = false } } },
        filters = { custom = { "^\\.git$" } },
        renderer = {
          highlight_git = "name",
          highlight_opened_files = "name",
          icons = {
            show = { file = false, folder = false, git = false, modified = false, diagnostics = false, bookmarks = false },
            glyphs = { folder = { arrow_closed = ">", arrow_open = "v" } },
          },
        },
        on_attach = function(bufnr)
          api.map.on_attach.default(bufnr)
          local opts = { buffer = bufnr, silent = true, nowait = true }
          vim.keymap.set("n", "<C-e>", toggle_tree, opts)
          for _, key in ipairs({ "<CR>", "o", "O", "<Right>", "<2-LeftMouse>" }) do
            vim.keymap.set("n", key, require("config.file-windows").open_tree_node, opts)
          end
          vim.keymap.set("n", "<Left>", api.node.navigate.parent_close, opts)
        end,
      })

      vim.api.nvim_create_autocmd("VimEnter", {
        group = vim.api.nvim_create_augroup("OpenFileExplorer", { clear = true }),
        callback = function()
          if #vim.api.nvim_list_uis() == 0 or vim.o.diff or vim.bo.buftype ~= "" then
            return
          end
          local path = vim.api.nvim_buf_get_name(0)
          if vim.fn.isdirectory(path) == 1 then
            api.tree.open({ path = path })
          else
            local editing_win = vim.api.nvim_get_current_win()
            api.tree.open({ find_file = true })
            vim.api.nvim_set_current_win(editing_win)
          end
        end,
      })
    end,
  },
}
