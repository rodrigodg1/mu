"""Apply checked integration points to the pinned OpenMU Shared sources."""
from pathlib import Path
import shutil
import sys

def replace(path, old, new):
    text=path.read_text(encoding='utf-8-sig')
    if text.count(old)!=1:
        raise ValueError('Upstream integration point changed: '+path.name)
    path.write_text(text.replace(old,new))

def patch(root):
    here=Path(__file__).parent
    destination=root/'Components/ItemEdit'
    for name in ('ItemCatalog.razor','CatalogChoice.cs','CatalogPlacement.cs','CatalogItemFactory.cs','CatalogOptionField.razor'):
        shutil.copyfile(here/name,destination/name)
    shutil.copyfile(here/'Shared.csproj',root/'MUnique.OpenMU.Web.Shared.csproj')
    shutil.copyfile(here/'QuickCharacter.razor',root/'Components/Form/QuickCharacter.razor')
    shutil.copyfile(here/'PanelTheme.razor',root/'Components/PanelTheme.razor')
    with (root/'Components/ThemeSelector.razor').open('a') as theme:
        theme.write('\n<PanelTheme />\n')
    replace(root/'Components/Form/AutoForm.razor', '@typeparam T', '@typeparam T\n@inject NavigationManager MuNavigation')
    replace(root/'Components/Form/AutoForm.razor', '<DataAnnotationsValidator />', '<DataAnnotationsValidator />\n        @if (Model is MUnique.OpenMU.DataModel.Entities.Character character) { <QuickCharacter Character="character" /> }')
    replace(root/'Components/Form/AutoFields.cs', '    public string? SearchTerm { get; set; }', '''    public string? SearchTerm { get; set; }
    [Parameter] public string[]? IncludeNames { get; set; }
    [Parameter] public string[]? ExcludeNames { get; set; }''')
    replace(root/'Components/Form/AutoFields.cs', '.Where(this.IsMatch)', '''.Where(p => this.IncludeNames is null || this.IncludeNames.Contains(p.Property.Name))
                    .Where(p => this.ExcludeNames is null || !this.ExcludeNames.Contains(p.Property.Name))
                    .Where(this.IsMatch)''')
    replace(root/'Components/Form/AutoForm.razor', '<AutoFields HideCollections="@this.HideCollections" SearchTerm="@this._currentSearchTerm" />', '''@if (Model is MUnique.OpenMU.DataModel.Entities.Character || Model is MUnique.OpenMU.DataModel.Entities.Account)
        {
            var isCharacter = Model is MUnique.OpenMU.DataModel.Entities.Character;
            var items = isCharacter ? new[] { "Inventory" } : new[] { "Vault", "IsVaultExtended" };
            var people = isCharacter ? new[] { "LearnedSkills", "QuestStates", "Attributes", "DropItemGroups" } : new[] { "Characters", "Attributes", "AttributeGrants", "UnlockedCharacterClasses" };
            var general = isCharacter ? new[] { "Name", "CharacterSlot", "CharacterClass", "CurrentMap", "PositionX", "PositionY", "CharacterStatus" } : new[] { "LoginName", "PasswordHash", "State", "EMail", "LanguageIsoCode", "SecurityCode", "VaultPassword" };
            var grouped = items.Concat(people).Concat(general).ToArray();
            <nav class="mu-sections" aria-label="Seções de edição">
                <a href="@(MuNavigation.Uri.Split('#')[0] + "#mu-general")">Dados gerais</a><a href="@(MuNavigation.Uri.Split('#')[0] + "#mu-items")">@(isCharacter ? "Inventário" : "Baú")</a><a href="@(MuNavigation.Uri.Split('#')[0] + "#mu-people")">@(isCharacter ? "Habilidades e atributos" : "Personagens")</a><a href="@(MuNavigation.Uri.Split('#')[0] + "#mu-advanced")">Avançado</a>
            </nav>
            <section class="mu-panel" id="mu-general"><h3>Dados gerais</h3><div class="mu-fields"><AutoFields IncludeNames="general" HideCollections="@this.HideCollections" SearchTerm="@this._currentSearchTerm" /></div></section>
            <section class="mu-panel" id="mu-items"><h3>@(isCharacter ? "Inventário e itens" : "Baú e itens")</h3><AutoFields IncludeNames="items" HideCollections="@this.HideCollections" SearchTerm="@this._currentSearchTerm" /></section>
            <section class="mu-panel" id="mu-people"><h3>@(isCharacter ? "Habilidades, quests e atributos" : "Personagens e permissões")</h3><AutoFields IncludeNames="people" HideCollections="@this.HideCollections" SearchTerm="@this._currentSearchTerm" /></section>
            <details class="mu-panel" id="mu-advanced" open="@(!string.IsNullOrWhiteSpace(this._currentSearchTerm))"><summary>Configurações avançadas</summary><div class="mu-fields"><AutoFields ExcludeNames="grouped" HideCollections="@this.HideCollections" SearchTerm="@this._currentSearchTerm" /></div></details>
        }
        else { <AutoFields HideCollections="@this.HideCollections" SearchTerm="@this._currentSearchTerm" /> }''')
    with (root/'Components/Form/AutoForm.razor').open('a') as form:
        form.write('''\n<style>
.mu-sections{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0}.mu-sections a{color:#725522;text-decoration:none;border:1px solid #c5a35e;border-radius:8px;padding:9px 14px;font-weight:600}.mu-sections a:hover,.mu-sections a:focus-visible{background:#eee1c4;color:#38290c;outline:2px solid #9d7a38}.mu-panel{border:1px solid #b8bec8;border-radius:12px;padding:20px;margin:16px 0;background:var(--bs-body-bg,#fff);color:var(--bs-body-color,#222)}.mu-panel h3,.mu-panel summary{font-size:1.1rem;font-weight:700;margin-bottom:16px}.mu-panel summary{cursor:pointer}.mu-fields{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:8px 18px}.mu-fields>div{min-width:0}.mu-panel:target{outline:2px solid #b18a42;scroll-margin-top:30px}@@media(max-width:600px){.mu-panel{padding:14px}.mu-sections a{flex:1 1 40%;text-align:center}}
</style>''')
    replace(root/'Components/ItemEdit/ItemEdit.razor',
            '<LookupField @bind-Value="@_viewModel.Definition" />',
            '<ItemCatalog PickOnly="true" CurrentDefinition="@_viewModel.Definition" OnChoose="ChooseCatalogDefinition" />')
    replace(root/'Components/ItemEdit/ItemEdit.razor.cs',
            '    private ItemViewModel? _viewModel;',
            '''    private ItemViewModel? _viewModel;
    private void ChooseCatalogDefinition(CatalogChoice choice)
    {
        if (this._viewModel is { } model && choice.Items.Count == 1)
            model.Definition = choice.Items[0];
    }
    private void ToggleCatalogExcellent(IncreasableItemOption option, bool selected)
    {
        if (this._viewModel is not { } model) return;
        if (selected && !model.ExcellentOptions.Contains(option)) model.ExcellentOptions.Add(option);
        if (!selected) model.ExcellentOptions.Remove(option);
    }
    private void ToggleCatalogWing(IncreasableItemOption option, bool selected)
    {
        if (this._viewModel is not { } model) return;
        if (selected && !model.WingOptions.Contains(option)) model.WingOptions.Add(option);
        if (!selected) model.WingOptions.Remove(option);
    }
''')
    path=root/'Components/ItemEdit/ItemEdit.razor'
    old='''        <MultiLookupField
            @bind-Value="@this._viewModel.ExcellentOptions"
            CaptionFactory=@this.CaptionFactory
            ExplicitLookupController="@(new EnumerableLookupController(this._viewModel.PossibleExcellentOptions.SelectMany(o => o.PossibleOptions)))" />'''
    replace(path,old,'''        <fieldset class="mu-option-list"><legend>Opções Excellent</legend>
        @foreach (var option in this._viewModel.PossibleExcellentOptions.SelectMany(o => o.PossibleOptions))
        {
            <label><input type="checkbox" checked="@this._viewModel.ExcellentOptions.Contains(option)" @onchange="e => ToggleCatalogExcellent(option, e.Value is true)" /> @this.CaptionFactory(option)</label>
        }
        </fieldset>''')
    replace(path,old.replace('ExcellentOptions','WingOptions'),'''        <fieldset class="mu-option-list"><legend>Opções das asas</legend>
        @foreach (var option in this._viewModel.PossibleWingOptions.SelectMany(o => o.PossibleOptions))
        {
            <label><input type="checkbox" checked="@this._viewModel.WingOptions.Contains(option)" @onchange="e => ToggleCatalogWing(option, e.Value is true)" /> @this.CaptionFactory(option)</label>
        }
        </fieldset>''')
    text=path.read_text().replace('<LookupField','<CatalogOptionField').replace('</LookupField>','</CatalogOptionField>')
    path.write_text(text)
    path=root/'Components/Form/ItemStorageField.razor'
    replace(path,'<div class="col-7 right-column">','''<div class="col-7 right-column">
                @if (this._storageType == StorageType.Inventory) { <div class="alert alert-info">Os itens do catálogo entram na mochila. Para a asa aparecer no personagem, equipe-a no jogo no espaço de asas e salve; confira a classe e os requisitos do item.</div> }
                <ItemCatalog OnChoose="AddCatalogSelection" />
                @if (this._catalogMessage is not null) { <div role="status" class="alert alert-info">@this._catalogMessage</div> }''')
    replace(path,'    private Item? _selectedItem;', '''    private Item? _selectedItem;
    private string? _catalogMessage;
    private void AddCatalogSelection(CatalogChoice choice)
    {
        if (this.CurrentValue is not { } storage) return;
        var slots = CatalogPlacement.Plan(choice.Items, storage.Items, this._storageType, this._numberOfExtensions);
        if (slots is null)
        {
            this._catalogMessage = "Não há espaço para toda a seleção. Nenhum item foi adicionado.";
            return;
        }
        for (int i = 0; i < choice.Items.Count; i++)
        {
            var item = CatalogItemFactory.Create(choice.Items[i], choice, this.PersistenceContext);
            item.ItemSlot = slots[i];
            storage.Items.Add(item);
            this._selectedItem = item;
        }
        this.EditContext.NotifyFieldChanged(this.FieldIdentifier);
        this._catalogMessage = $"{choice.Items.Count} item(ns) preparado(s). Revise a grade e salve o personagem ou a conta.";
    }
''')
    replace(path,'@using MUnique.OpenMU.DataModel.Entities','@using MUnique.OpenMU.GameLogic\n@using MUnique.OpenMU.DataModel.Entities')

if __name__=='__main__': patch(Path(sys.argv[1]))
