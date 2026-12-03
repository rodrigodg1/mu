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
    replace(root/'Components/Form/AutoForm.razor', '<DataAnnotationsValidator />', '<DataAnnotationsValidator />\n        @if (Model is MUnique.OpenMU.DataModel.Entities.Character character) { <QuickCharacter Character="character" /> }')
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
