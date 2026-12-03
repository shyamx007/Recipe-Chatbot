import React, { memo, useCallback, useMemo, useState } from "react";
import {
  ShoppingCart,
  Plus,
  Trash2,
  CheckCircle2,
  Circle,
} from "lucide-react";
import { RecipeImage } from "../components/RecipeImage";

const ShoppingListItemRow = memo(function ShoppingListItemRow({
  item,
  onTogglePurchased,
  onDeleteShoppingItem,
}) {
  return (
    <li className={`shop-row ${item.is_purchased ? "purchased" : ""}`}>
      <button
        type="button"
        className="check-toggle"
        onClick={() => onTogglePurchased(item)}
        aria-label={item.is_purchased ? "Mark unpurchased" : "Mark purchased"}
      >
        {item.is_purchased ? (
          <CheckCircle2 size={20} className="text-green" />
        ) : (
          <Circle size={20} />
        )}
      </button>
      {item.recipe_image_url && (
        <RecipeImage
          src={item.recipe_image_url}
          alt={item.recipe_title || item.ingredient_name}
          className="shop-recipe-thumb"
        />
      )}
      <div className="shop-item-text">
        <strong>{item.ingredient_name}</strong>
        <span>
          {item.quantity ? `${item.quantity} • ` : ""}
          {item.recipe_title ? `For ${item.recipe_title}` : item.category}
        </span>
      </div>
      <button
        type="button"
        className="icon-danger-btn"
        onClick={() => onDeleteShoppingItem(item.id)}
        aria-label={`Remove ${item.ingredient_name}`}
      >
        <Trash2 size={16} />
      </button>
    </li>
  );
});

export const ShoppingListPage = memo(function ShoppingListPage({
  shoppingItems,
  onAddShoppingItem,
  onTogglePurchased,
  onDeleteShoppingItem,
}) {
  const [newItemName, setNewItemName] = useState("");
  const [newItemQty, setNewItemQty] = useState("");

  const pendingCount = useMemo(
    () => shoppingItems.filter((i) => !i.is_purchased).length,
    [shoppingItems]
  );

  const handleAdd = useCallback(
    (e) => {
      e.preventDefault();
      const name = newItemName.trim();
      if (!name) return;
      onAddShoppingItem(name, newItemQty.trim());
      setNewItemName("");
      setNewItemQty("");
    },
    [newItemName, newItemQty, onAddShoppingItem]
  );

  return (
    <div className="page-stack">
      <section className="surface-card">
        <div className="section-head-row">
          <div>
            <h1>Shopping List</h1>
            <p className="muted-text">
              Missing ingredients added from recipes appear here and persist in SQLite.
            </p>
          </div>
          <span className="count-badge">{pendingCount} left</span>
        </div>

        <form className="shopping-add-form" onSubmit={handleAdd}>
          <input
            type="text"
            value={newItemName}
            onChange={(e) => setNewItemName(e.target.value)}
            placeholder="Add grocery item (e.g., Paneer)"
            aria-label="New shopping item"
          />
          <input
            type="text"
            value={newItemQty}
            onChange={(e) => setNewItemQty(e.target.value)}
            placeholder="Qty (250g)"
            className="qty-input"
            aria-label="Quantity"
          />
          <button type="submit" className="btn-primary-sm">
            <Plus size={16} /> Add
          </button>
        </form>

        {shoppingItems.length === 0 ? (
          <div className="empty-state">
            <ShoppingCart size={28} className="text-green" />
            <p>Your shopping list is empty.</p>
          </div>
        ) : (
          <ul className="shopping-list">
            {shoppingItems.map((item) => (
              <ShoppingListItemRow
                key={item.id}
                item={item}
                onTogglePurchased={onTogglePurchased}
                onDeleteShoppingItem={onDeleteShoppingItem}
              />
            ))}
          </ul>
        )}
      </section>
    </div>
  );
});

export default ShoppingListPage;
