return {
  {
    "rebelot/kanagawa.nvim",
    pin = true,
    lazy = false,
    priority = 1000,
    config = function()
      vim.opt.termguicolors = true
      vim.opt.background = "dark"
      require("kanagawa").setup({
        background = { dark = "wave", light = "lotus" },
        colors = {
          theme = {
            -- Orange accents with distinct syntax colours on the supplied grey background.
            lotus = {
              ui = {
                fg = "#616161", fg_dim = "#616161", fg_reverse = "#FFFFFF",
                bg = "#F3F3F3", bg_dim = "#F3F3F3", bg_gutter = "#F3F3F3",
                bg_m3 = "#DEDEDE", bg_m2 = "#E8E8E8", bg_m1 = "#EEEEEE",
                bg_p1 = "#EDEDED", bg_p2 = "#E6E6E6",
                special = "#A64B00", nontext = "#929292", whitespace = "#D0D0D0",
                bg_search = "#F6DF94", bg_visual = "#F3D8BF",
                pmenu = {
                  fg = "#616161", fg_sel = "#803500", bg = "#FAFAFA",
                  bg_sel = "#F3D8BF", bg_sbar = "#E8E8E8", bg_thumb = "#B5B5B5",
                },
                float = {
                  fg = "#616161", bg = "#FAFAFA",
                  fg_border = "#B0B0B0", bg_border = "#FAFAFA",
                },
              },
              syn = {
                string = "#426B20", variable = "#616161", number = "#A34021",
                constant = "#8B3E75", identifier = "#616161", parameter = "#805818",
                fun = "#A64B00", statement = "#8930A8", keyword = "#8930A8",
                operator = "#505050", preproc = "#8930A8", type = "#006F80",
                regex = "#A34021", deprecated = "#929292", comment = "#707070",
                punct = "#616161", special1 = "#A64B00", special2 = "#805818",
                special3 = "#8930A8",
              },
              diag = {
                error = "#D02020", warning = "#946200", info = "#0072CF",
                hint = "#007786", ok = "#227A16",
              },
              vcs = { added = "#227A16", removed = "#D02020", changed = "#946200" },
              diff = {
                add = "#DCEED6", delete = "#F4DADA", change = "#DBEAF7", text = "#C1DDF3",
              },
            },
          },
        },
        overrides = function(colors)
          if require("kanagawa")._CURRENT_THEME ~= "lotus" then return {} end
          local syn = colors.theme.syn
          return {
            Keyword = { italic = false },
            Statement = { bold = false },
            Boolean = { fg = syn.keyword, bold = false },
            ["@keyword.return"] = { italic = false },
            ["@keyword.exception"] = { bold = false },
            ["@type.builtin"] = { fg = syn.type },
            ["@type.qualifier"] = { fg = syn.keyword },
            ["@storageclass"] = { fg = syn.keyword },
            ["@parameter"] = { fg = syn.parameter, italic = true },
            ["@variable.parameter"] = { fg = syn.parameter, italic = true },
            ["@property"] = { fg = syn.identifier },
            ["@field"] = { fg = syn.identifier },
            ["@punctuation.bracket"] = { fg = syn.punct },
            ["@lsp.type.type"] = { fg = syn.type },
            ["@lsp.type.struct"] = { fg = syn.type },
            ["@lsp.type.enum"] = { fg = syn.type },
            ["@lsp.type.class"] = { fg = syn.type },
            ["@lsp.typemod.type.defaultLibrary"] = { fg = syn.type },
            NvimTreeNormal = { fg = colors.theme.ui.fg, bg = "#EEEEEE" },
            WinSeparator = { fg = "#CCCCCC", bg = colors.theme.ui.bg },
            GitSignsCurrentLineBlame = { fg = "#707070", italic = true },
          }
        end,
      })
      vim.cmd("colorscheme kanagawa")
    end,
  },
  {
    "f-person/auto-dark-mode.nvim",
    pin = true,
    lazy = false,
    dependencies = { "rebelot/kanagawa.nvim" },
    opts = { fallback = "dark" },
  },
}
