import Home from "../../page";

export default async function ChatPage({ params }) {
    const { id } = await params;
    return <Home initialChatId={id} />;
}
