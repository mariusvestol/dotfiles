return {
  {
    "nvim-treesitter/nvim-treesitter",
    tag = "v0.9.2", -- Parser/query versions compatible with Neovim 0.9.5.
    pin = true,
    lazy = false,
    build = ":TSUpdate",
    config = function()
      require("nvim-treesitter.configs").setup({
        ensure_installed = { "c", "cpp", "markdown", "markdown_inline" },
        auto_install = false,
        highlight = { enable = true },
      })
    end,
  },
  {
    "MeanderingProgrammer/render-markdown.nvim",
    tag = "v8.15.0",
    pin = true,
    ft = { "markdown" },
    dependencies = { "nvim-treesitter/nvim-treesitter" },
    keys = {
      { "<F6>", "<Cmd>RenderMarkdown toggle<CR>", mode = { "n", "i" }, ft = "markdown", desc = "Toggle Markdown rendering" },
    },
    opts = {
      render_modes = { "n", "c" }, -- Show the original Markdown while typing.
      heading = { sign = false, icons = { "# ", "## ", "### ", "#### ", "##### ", "###### " } },
      code = { sign = false, language_icon = false },
      bullet = { icons = { "●", "○", "◆", "◇" } },
      checkbox = { unchecked = { icon = "[ ] " }, checked = { icon = "[x] " } },
      link = { enabled = false },
    },
  },
}
