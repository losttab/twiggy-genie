export type Diet = "veg" | "nonveg" | "jain" | "eggetarian";
export type Profile = {
  city: string; address: string | null; diet: Diet; allergens: string[];
  budget: number; lat: number | null; lng: number | null;
};
export type ProfileUpdate = Omit<Profile, "address" | "lat" | "lng"> & {
  address: string; lat?: number | null; lng?: number | null;
};

export type Conversation = { conversationId: string; updatedAt: string; turns: number };
export type ConversationMessage = {
  position: number; role: "user" | "assistant"; content: string; response: GenieResponse | null;
};
export type GeniePrompt = { message: string; conversationId?: string; requestId?: string };
export type Dish = {
  id: string; restaurant_id: string; name: string; veg_type: "veg" | "egg" | "nonveg";
  jain_friendly: boolean; spice_level: number; allergens: string[]; price: number;
  prep_minutes: number; rating: number; etaMinutes: number;
};
type Destination = "coordinates" | "city_center";
export type Restaurant = {
  id: string; name: string; city: string; cuisine: string; lat: number; lng: number;
  is_open: boolean; rating: number; price_band: number; open_hours: string;
  travelMinutes: number; destination: Destination; items: Dish[];
  minPrice: number | null; etaMinutes: number | null;
};
export type CartItem = { dishId: string; name: string; quantity: number; unitPrice: number; subtotal: number };
export type Cart = {
  restaurantId?: string | null; items: CartItem[]; total: number; spendingLimit: number | null;
  warnings: string[]; travelMinutes?: number | null; destination?: Destination | null; etaMinutes: number;
};
export type CartChange =
  | { action: "update"; dishId: string; quantity: number }
  | { action: "remove"; dishId: string };
export type OrderPreview = Cart & { confirmationId: string; expiresAt: string };
export type Order = {
  id: string; status: "PLACED" | "ACCEPTED" | "PREPARING" | "OUT_FOR_DELIVERY" | "DELIVERED" | "CANCELLED";
  total: number; eta_minutes: number; created_at: string;
};
export type OrderDetails = Order & {
  items: { dish_id: string; dish_name: string; quantity: number; unit_price: number }[];
};
export type CommerceResult = { restaurants: Restaurant[] } | Restaurant | Cart | OrderPreview | Order | OrderDetails;

export type ActionProposal =
  | { action: "add_to_cart" | "add_and_preview"; dishId: string; quantity?: number; spendingLimit?: number | null }
  | { action: "set_quantity"; dishId: string; quantity: number }
  | { action: "preview_order"; spendingLimit?: number | null }
  | { action: "prepare_cancel"; orderId: string };

type Confirmation = {
  pendingId: string; expiresAt: string;
  requiresHighValueAcknowledgement: boolean; requiresBudgetOverrunConsent: boolean;
};
export type PendingAction = Confirmation & (
  | { action: "confirm_order"; confirmationId: string; approvedTotal: number; orderId?: null }
  | { action: "confirm_cancel"; orderId: string; confirmationId?: null; approvedTotal?: null }
);
export type ActionControl = { requestId: string; expectedRevision: number } & (
  ActionProposal | {
    action: "confirm_order" | "confirm_cancel"; pendingId: string; approved: boolean;
    approvedTotal?: number | null; acknowledgeHighValue?: boolean; acceptBudgetOverrun?: boolean;
  }
);
export type GenieResponse = {
  reply: string; toolsUsed: string[]; results: CommerceResult[];
  conversationId: string | null;
  actionProposal?: ActionProposal; pendingAction?: PendingAction;
};
