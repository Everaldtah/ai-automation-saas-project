import { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { ScrollArea } from '@/components/ui/scroll-area';
import { emailsApi } from '@/lib/api';
import { Email } from '@/types';
import { 
  Mail, RefreshCw, Loader2, Brain, Send, Trash2,
  Inbox, ArrowLeft, CheckCircle 
} from 'lucide-react';
import { toast } from 'sonner';

export default function Emails() {
  const [emails, setEmails] = useState<Email[]>([]);
  const [selectedEmail, setSelectedEmail] = useState<Email | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [processing, setProcessing] = useState<number | null>(null);
  const [aiResult, setAiResult] = useState<any>(null);
  const [showAiDialog, setShowAiDialog] = useState(false);

  const fetchEmails = async () => {
    try {
      const response = await emailsApi.getAll({ limit: 50 });
      setEmails(response.data);
    } catch (error) {
      console.error('Failed to fetch emails:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchEmails();
  }, []);

  const handleRefresh = async () => {
    setRefreshing(true);
    try {
      await emailsApi.fetch();
      await fetchEmails();
      toast.success('Emails refreshed');
    } catch (error) {
      console.error('Failed to refresh emails:', error);
      toast.error('Failed to refresh emails');
    } finally {
      setRefreshing(false);
    }
  };

  const handleProcessWithAI = async (emailId: number) => {
    setProcessing(emailId);
    try {
      const response = await emailsApi.processWithAI(emailId);
      setAiResult(response.data);
      setShowAiDialog(true);
      fetchEmails();
    } catch (error) {
      console.error('Failed to process email:', error);
      toast.error('Failed to process email with AI');
    } finally {
      setProcessing(null);
    }
  };

  const handleSendReply = async (emailId: number, replyText: string) => {
    try {
      await emailsApi.sendReply(emailId, replyText);
      toast.success('Reply sent successfully');
      fetchEmails();
    } catch (error) {
      console.error('Failed to send reply:', error);
      toast.error('Failed to send reply');
    }
  };

  const handleDelete = async (emailId: number) => {
    if (!confirm('Are you sure you want to delete this email?')) return;
    try {
      await emailsApi.delete(emailId);
      setSelectedEmail(null);
      fetchEmails();
      toast.success('Email deleted');
    } catch (error) {
      console.error('Failed to delete email:', error);
      toast.error('Failed to delete email');
    }
  };

  const getCategoryColor = (category?: string) => {
    switch (category) {
      case 'inquiry': return 'bg-blue-100 text-blue-800';
      case 'support': return 'bg-purple-100 text-purple-800';
      case 'sales': return 'bg-green-100 text-green-800';
      case 'complaint': return 'bg-red-100 text-red-800';
      default: return 'bg-slate-100 text-slate-800';
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="h-8 w-8 animate-spin text-slate-400" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">Emails</h1>
          <p className="text-slate-600 mt-1">Manage and respond to business emails</p>
        </div>
        
        <Button 
          variant="outline" 
          onClick={handleRefresh}
          disabled={refreshing}
        >
          {refreshing ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <RefreshCw className="h-4 w-4" />
          )}
          <span className="ml-2">Fetch New</span>
        </Button>
      </div>

      {/* Email View */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 h-[600px]">
        {/* Email List */}
        <Card className="lg:col-span-1 overflow-hidden">
          <CardHeader className="pb-3">
            <CardTitle className="flex items-center">
              <Inbox className="mr-2 h-5 w-5" />
              Inbox ({emails.filter(e => !e.is_read).length})
            </CardTitle>
          </CardHeader>
          <ScrollArea className="h-[500px]">
            <div className="space-y-1 p-2">
              {emails.map((email) => (
                <button
                  key={email.id}
                  onClick={() => setSelectedEmail(email)}
                  className={`w-full text-left p-3 rounded-lg transition-colors ${
                    selectedEmail?.id === email.id 
                      ? 'bg-blue-50 border-blue-200' 
                      : 'hover:bg-slate-50'
                  } ${!email.is_read ? 'bg-slate-50' : ''}`}
                >
                  <div className="flex items-start justify-between">
                    <div className="flex-1 min-w-0">
                      <p className={`font-medium truncate ${!email.is_read ? 'text-slate-900' : 'text-slate-600'}`}>
                        {email.sender_name || email.sender}
                      </p>
                      <p className="text-sm text-slate-500 truncate">
                        {email.subject}
                      </p>
                      <p className="text-xs text-slate-400 mt-1 line-clamp-2">
                        {email.body_text?.substring(0, 100)}...
                      </p>
                    </div>
                    <div className="flex flex-col items-end space-y-1">
                      <span className="text-xs text-slate-400">
                        {email.received_at 
                          ? new Date(email.received_at).toLocaleDateString()
                          : ''
                        }
                      </span>
                      {email.category && (
                        <Badge className={`text-xs ${getCategoryColor(email.category)}`}>
                          {email.category}
                        </Badge>
                      )}
                    </div>
                  </div>
                </button>
              ))}
              
              {!emails.length && (
                <div className="text-center py-8 text-slate-500">
                  <Mail className="mx-auto h-8 w-8 mb-2 opacity-50" />
                  <p>No emails yet</p>
                </div>
              )}
            </div>
          </ScrollArea>
        </Card>

        {/* Email Detail */}
        <Card className="lg:col-span-2 overflow-hidden">
          {selectedEmail ? (
            <>
              <CardHeader className="border-b">
                <div className="flex items-start justify-between">
                  <div>
                    <CardTitle className="text-lg">{selectedEmail.subject}</CardTitle>
                    <p className="text-sm text-slate-500 mt-1">
                      From: {selectedEmail.sender_name || selectedEmail.sender} &lt;{selectedEmail.sender}&gt;
                    </p>
                    <p className="text-sm text-slate-500">
                      To: {selectedEmail.recipient}
                    </p>
                    {selectedEmail.received_at && (
                      <p className="text-sm text-slate-400">
                        {new Date(selectedEmail.received_at).toLocaleString()}
                      </p>
                    )}
                  </div>
                  <div className="flex space-x-2">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleProcessWithAI(selectedEmail.id)}
                      disabled={processing === selectedEmail.id}
                    >
                      {processing === selectedEmail.id ? (
                        <Loader2 className="h-4 w-4 animate-spin" />
                      ) : (
                        <Brain className="h-4 w-4" />
                      )}
                      <span className="ml-2">AI Process</span>
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleDelete(selectedEmail.id)}
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
                
                {selectedEmail.category && (
                  <div className="flex items-center space-x-2 mt-3">
                    <Badge className={getCategoryColor(selectedEmail.category)}>
                      {selectedEmail.category}
                    </Badge>
                    {selectedEmail.sentiment && (
                      <Badge variant="outline">
                        Sentiment: {selectedEmail.sentiment}
                      </Badge>
                    )}
                  </div>
                )}
              </CardHeader>
              
              <ScrollArea className="h-[400px]">
                <CardContent className="p-6">
                  <div className="prose max-w-none">
                    <div className="whitespace-pre-wrap text-slate-700">
                      {selectedEmail.body_text || selectedEmail.body_html || 'No content'}
                    </div>
                  </div>
                  
                  {/* AI Reply */}
                  {selectedEmail.ai_reply_generated && selectedEmail.ai_reply_text && (
                    <div className="mt-8 p-4 bg-blue-50 rounded-lg border border-blue-200">
                      <div className="flex items-center justify-between mb-3">
                        <h4 className="font-medium text-blue-900 flex items-center">
                          <Brain className="mr-2 h-4 w-4" />
                          AI Generated Reply
                        </h4>
                        {!selectedEmail.ai_reply_sent && (
                          <Button
                            size="sm"
                            onClick={() => handleSendReply(selectedEmail.id, selectedEmail.ai_reply_text!)}
                          >
                            <Send className="mr-2 h-4 w-4" />
                            Send Reply
                          </Button>
                        )}
                      </div>
                      <div className="whitespace-pre-wrap text-slate-700 bg-white p-4 rounded">
                        {selectedEmail.ai_reply_text}
                      </div>
                      {selectedEmail.ai_reply_sent && (
                        <div className="mt-2 flex items-center text-green-600 text-sm">
                          <CheckCircle className="mr-1 h-4 w-4" />
                          Reply sent
                        </div>
                      )}
                    </div>
                  )}
                </CardContent>
              </ScrollArea>
            </>
          ) : (
            <div className="flex items-center justify-center h-full text-slate-400">
              <div className="text-center">
                <Mail className="mx-auto h-12 w-12 mb-4" />
                <p>Select an email to view</p>
              </div>
            </div>
          )}
        </Card>
      </div>

      {/* AI Result Dialog */}
      <Dialog open={showAiDialog} onOpenChange={setShowAiDialog}>
        <DialogContent className="sm:max-w-[600px]">
          <DialogHeader>
            <DialogTitle className="flex items-center">
              <Brain className="mr-2 h-5 w-5" />
              AI Processing Result
            </DialogTitle>
          </DialogHeader>
          {aiResult && (
            <div className="space-y-4">
              <div className="flex items-center space-x-2">
                <Badge variant={aiResult.success ? 'default' : 'destructive'}>
                  {aiResult.success ? 'Success' : 'Failed'}
                </Badge>
              </div>
              
              {aiResult.result && (
                <div className="space-y-2">
                  <p className="font-medium">Actions Taken:</p>
                  <ul className="list-disc list-inside text-sm text-slate-600">
                    {aiResult.result.actions_taken?.map((action: string, i: number) => (
                      <li key={i}>{action}</li>
                    ))}
                  </ul>
                  
                  {aiResult.result.category && (
                    <p className="text-sm">
                      <span className="font-medium">Category:</span> {aiResult.result.category}
                    </p>
                  )}
                  
                  {aiResult.result.sentiment && (
                    <p className="text-sm">
                      <span className="font-medium">Sentiment:</span> {aiResult.result.sentiment}
                    </p>
                  )}
                </div>
              )}
              
              {aiResult.thinking && (
                <div className="p-3 bg-slate-100 rounded text-xs font-mono">
                  <p className="font-semibold mb-2">AI Thinking Process:</p>
                  <pre className="whitespace-pre-wrap">{aiResult.thinking}</pre>
                </div>
              )}
              
              {aiResult.error && (
                <div className="p-3 bg-red-50 text-red-700 rounded text-sm">
                  Error: {aiResult.error}
                </div>
              )}
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
