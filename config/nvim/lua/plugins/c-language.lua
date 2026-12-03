return {
  {
    "neovim/nvim-lspconfig",
    tag = "v1.8.0", -- Supports Neovim 0.9.
    pin = true,
    ft = { "c", "cpp", "objc", "objcpp", "cuda" },
    cmd = { "LspInfo", "LspStart", "LspStop", "LspRestart" },
    dependencies = {
      { "mason-org/mason.nvim", tag = "v1.11.0", pin = true, lazy = false, opts = {} },
      { "mason-org/mason-lspconfig.nvim", tag = "v1.32.0", pin = true },
    },
    config = function()
      require("mason-lspconfig").setup({ ensure_installed = { "clangd@23.1.0" } })
      require("lspconfig").clangd.setup({
        cmd = { "clangd", "--background-index" },
        on_attach = function(_, bufnr)
          local function map(mode, key, action, description)
            vim.keymap.set(mode, key, action, { buffer = bufnr, silent = true, desc = description })
          end
          map({ "n", "i" }, "<C-LeftMouse>", function()
            local mouse = vim.fn.getmousepos()
            if mouse.winid == 0 or mouse.line == 0 then
              return
            end
            vim.cmd("stopinsert")
            vim.api.nvim_set_current_win(mouse.winid)
            vim.api.nvim_win_set_cursor(mouse.winid, { mouse.line, mouse.column - 1 })
            vim.lsp.buf.definition()
          end, "Go to definition")
          map({ "n", "i" }, "<F12>", vim.lsp.buf.definition, "Go to definition")
          map("n", "gd", vim.lsp.buf.definition, "Go to definition")
          map("n", "K", vim.lsp.buf.hover, "Show function documentation")
          map("n", "gr", vim.lsp.buf.references, "Find references")
        end,
      })
    end,
  },
}
