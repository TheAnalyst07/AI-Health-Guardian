import {
  Component,
  OnInit,
  OnDestroy,
  inject,
  signal
} from '@angular/core';

import { FormsModule } from '@angular/forms';

import {
  HttpClient,
  HttpErrorResponse
} from '@angular/common/http';

import {
  Router,
  NavigationEnd
} from '@angular/router';

import {
  filter,
  Subscription
} from 'rxjs';

// ============================================================
// TYPES
// ============================================================

type ChatRole = 'assistant' | 'user';

type ResponseType =
  | 'general'
  | 'document'
  | 'guidance'
  | 'fallback';

interface ChatSource {
  page: number;
  text: string;
  score: number;
}

interface ChatMessage {
  id: number;
  role: ChatRole;
  content: string;
  timestamp: Date;
  sources?: ChatSource[];
  responseType?: ResponseType;
  disclaimer?: string;
}

interface ChatHistoryMessage {
  role: ChatRole;
  content: string;
}

interface ChatApiResponse {
  question: string;
  answer: string;
  response_type: ResponseType;
  sources: ChatSource[];
  topic: string | null;
  document_used: boolean;
  disclaimer: string;
}

interface QuickQuestion {
  label: string;
  question: string;
}

// ============================================================
// COMPONENT
// ============================================================

@Component({
  selector: 'app-ai-chatbot',
  standalone: true,
  imports: [FormsModule],
  templateUrl: './ai-chatbot.html',
  styleUrl: './ai-chatbot.scss'
})
export class AiChatbot implements OnInit, OnDestroy {

  private readonly http = inject(HttpClient);
  private readonly router = inject(Router);

  private readonly apiUrl =
    'http://localhost:8000/insurance-chatbot/chat';

  private readonly maxFileSize = 10 * 1024 * 1024;
  private readonly maxQuestionLength = 500;
  private readonly maxHistoryMessages = 10;

  private readonly welcomeDelay = 2000;
  private readonly welcomeDuration = 4000;

  private messageId = 1;

  private welcomeTimer?: ReturnType<typeof setTimeout>;
  private dismissTimer?: ReturnType<typeof setTimeout>;
  private scrollTimer?: ReturnType<typeof setTimeout>;

  private routerSubscription?: Subscription;

  // ==========================================================
  // DOCUMENT SECURITY
  // ==========================================================

  /*
   * Each source-bearing assistant message is associated
   * with the exact PDF used to generate its response.
   *
   * This prevents older source links from opening
   * a newly uploaded document.
   *
   * Files and object URLs are retained only in memory.
   */

  private readonly messageDocuments =
    new Map<number, File>();

  private readonly documentUrls =
    new Map<number, string>();

  // ==========================================================
  // CHAT STATE
  // ==========================================================

  isOpen = signal(false);
  isTyping = signal(false);
  isBackendAvailable = signal(true);

  userMessage = '';

  // ==========================================================
  // WELCOME STATE
  // ==========================================================

  showWelcome = signal(false);

  private welcomeCompleted = false;

  // ==========================================================
  // DOCUMENT STATE
  // ==========================================================

  selectedPolicyFile = signal<File | null>(null);

  documentError = signal('');
  chatError = signal('');

  // ==========================================================
  // INITIAL MESSAGE
  // ==========================================================

  messages = signal<ChatMessage[]>([
    {
      id: 1,
      role: 'assistant',
      content:
        'Hello! Welcome to AI Health Guardian. 👋\n\n' +
        'I am Health AI, your virtual insurance assistant.\n\n' +
        'How can I help you today?\n\n' +
        'I can explain insurance terms, help with claims, ' +
        'or search your uploaded insurance policy.',
      timestamp: new Date()
    }
  ]);

  // ==========================================================
  // QUICK QUESTIONS
  // ==========================================================

  readonly quickQuestions: QuickQuestion[] = [
    {
      label: '🏥 Platform',
      question: 'How does this platform work?'
    },
    {
      label: '💰 Co-payment',
      question: 'What is co-payment?'
    },
    {
      label: '⏳ Waiting Period',
      question: 'What is a waiting period?'
    },
    {
      label: '📄 My Policy',
      question: 'What is my policy waiting period?'
    },
    {
      label: '⚠️ Claim Rejection',
      question: 'My claim was rejected. What should I do?'
    },
    {
      label: '📝 Claim Appeal',
      question: 'How do I prepare a claim appeal?'
    }
  ];

  // ==========================================================
  // INITIALIZATION
  // ==========================================================

  ngOnInit(): void {

    if (typeof window === 'undefined') {
      return;
    }

    window.addEventListener(
      'scroll',
      this.handlePageScroll,
      { passive: true }
    );

    this.scheduleWelcomeForCurrentRoute();

    this.routerSubscription = this.router.events
      .pipe(
        filter(
          (event): event is NavigationEnd =>
            event instanceof NavigationEnd
        )
      )
      .subscribe(() => {
        this.scheduleWelcomeForCurrentRoute();
      });
  }

  // ==========================================================
  // COMPONENT CLEANUP
  // ==========================================================

  ngOnDestroy(): void {

    this.clearWelcomeTimers();

    if (this.scrollTimer !== undefined) {
      clearTimeout(this.scrollTimer);
      this.scrollTimer = undefined;
    }

    this.routerSubscription?.unsubscribe();

    if (typeof window !== 'undefined') {
      window.removeEventListener(
        'scroll',
        this.handlePageScroll
      );
    }

    // Release document object URLs and references.
    this.releaseAllDocumentReferences();

    this.selectedPolicyFile.set(null);
  }

  // ==========================================================
  // DASHBOARD DETECTION
  // ==========================================================

  private isDashboardRoute(): boolean {

    const path = this.router.url
      .split('?')[0]
      .split('#')[0];

    return (
      path === '/' ||
      path === '/dashboard' ||
      path === '/dashboard/'
    );
  }

  // ==========================================================
  // AUTOMATIC WELCOME
  // ==========================================================

  private scheduleWelcomeForCurrentRoute(): void {

    if (typeof window === 'undefined') {
      return;
    }

    this.clearWelcomeTimers();

    if (!this.isDashboardRoute()) {
      this.showWelcome.set(false);
      return;
    }

    if (
      this.isOpen() ||
      this.welcomeCompleted
    ) {
      return;
    }

    if (window.scrollY > 80) {
      this.welcomeCompleted = true;
      return;
    }

    this.welcomeTimer = setTimeout(() => {

      if (
        !this.isDashboardRoute() ||
        this.isOpen() ||
        this.welcomeCompleted ||
        window.scrollY > 80
      ) {
        return;
      }

      this.showWelcome.set(true);

      this.dismissTimer = setTimeout(() => {
        this.dismissWelcome();
      }, this.welcomeDuration);

    }, this.welcomeDelay);
  }

  // ==========================================================
  // SCROLL DISMISSAL
  // ==========================================================

  private readonly handlePageScroll = (): void => {

    if (this.showWelcome()) {
      this.dismissWelcome();
      return;
    }

    if (
      !this.welcomeCompleted &&
      window.scrollY > 80
    ) {
      this.welcomeCompleted = true;
      this.clearWelcomeTimers();
    }
  };

  // ==========================================================
  // CLEAR WELCOME TIMERS
  // ==========================================================

  private clearWelcomeTimers(): void {

    if (this.welcomeTimer !== undefined) {
      clearTimeout(this.welcomeTimer);
      this.welcomeTimer = undefined;
    }

    if (this.dismissTimer !== undefined) {
      clearTimeout(this.dismissTimer);
      this.dismissTimer = undefined;
    }
  }

  // ==========================================================
  // DISMISS WELCOME
  // ==========================================================

  dismissWelcome(): void {

    this.showWelcome.set(false);
    this.welcomeCompleted = true;

    this.clearWelcomeTimers();
  }

  // ==========================================================
  // OPEN CHAT FROM WELCOME
  // ==========================================================

  openFromWelcome(): void {

    this.dismissWelcome();

    this.isOpen.set(true);
    this.scheduleScroll();
  }

  // ==========================================================
  // TOGGLE CHAT
  // ==========================================================

  toggleChat(): void {

    this.dismissWelcome();

    this.isOpen.update(value => !value);

    if (this.isOpen()) {
      this.scheduleScroll();
    }
  }

  closeChat(): void {
    this.isOpen.set(false);
  }

  // ==========================================================
  // PDF VALIDATION
  // ==========================================================

  private isValidPdf(file: File): boolean {

    return (
      file.name.toLowerCase().endsWith('.pdf') &&
      (!file.type || file.type === 'application/pdf') &&
      file.size > 0 &&
      file.size <= this.maxFileSize
    );
  }

  // ==========================================================
  // SELECT POLICY
  // ==========================================================

  onPolicyFileSelected(event: Event): void {

    if (this.isTyping()) {
      return;
    }

    const input = event.target as HTMLInputElement;
    const file = input.files?.[0] ?? null;

    this.documentError.set('');

    if (!file) {
      return;
    }

    if (!this.isValidPdf(file)) {

      this.documentError.set(
        'Please select a valid PDF under 10 MB.'
      );

      input.value = '';
      return;
    }

    this.selectedPolicyFile.set(file);

    this.addMessage(
      'assistant',
      `Policy selected: ${file.name}\n\n` +
      'You can now ask questions about this document.'
    );

    // Clear the native file input.
    // The selected File remains in the component signal.
    input.value = '';
  }

  // ==========================================================
  // REMOVE POLICY
  // ==========================================================

  removePolicyFile(): void {

    if (this.isTyping()) {
      return;
    }

    this.selectedPolicyFile.set(null);
    this.documentError.set('');

    this.addMessage(
      'assistant',
      'Your policy has been removed. ' +
      'You can continue asking general insurance questions.'
    );

    /*
     * Existing source references remain associated
     * with their original documents until chat is
     * cleared or the component is destroyed.
     */
  }

  // ==========================================================
  // ASSOCIATE RESPONSE WITH ORIGINAL PDF
  // ==========================================================

  private associateDocumentWithMessage(
    messageId: number,
    file: File | null,
    sources: ChatSource[]
  ): void {

    if (!file || sources.length === 0) {
      return;
    }

    this.messageDocuments.set(messageId, file);
  }

  // ==========================================================
  // OPEN ORIGINAL PDF SOURCE
  // ==========================================================

  openSourcePage(
    page: number,
    messageId: number
  ): void {

    if (typeof window === 'undefined') {
      return;
    }

    this.documentError.set('');

    if (!Number.isInteger(page) || page < 1) {

      this.documentError.set(
        'Invalid source page number.'
      );

      return;
    }

    const file = this.messageDocuments.get(messageId);

    if (!file) {

      this.documentError.set(
        'The original document is no longer available. ' +
        'Please upload it again.'
      );

      return;
    }

    let pdfUrl = this.documentUrls.get(messageId);

    if (!pdfUrl) {

      pdfUrl = URL.createObjectURL(file);

      this.documentUrls.set(
        messageId,
        pdfUrl
      );
    }

    const viewerUrl = `${pdfUrl}#page=${page}`;

    /*
     * The URL belongs to the document associated
     * with this particular assistant message.
     *
     * Do not revoke immediately after opening.
     * The PDF viewer may still need the URL.
     */

    const viewer = window.open(
      viewerUrl,
      '_blank'
    );

    if (!viewer) {

      this.documentError.set(
        'Unable to open the PDF. ' +
        'Please allow popups for this website.'
      );

      return;
    }

    try {
      viewer.opener = null;
    } catch {
      // Some browser environments restrict opener access.
    }
  }

  // ==========================================================
  // RELEASE DOCUMENT REFERENCES
  // ==========================================================

  private releaseAllDocumentReferences(): void {

    if (typeof window !== 'undefined') {

      for (const url of this.documentUrls.values()) {

        URL.revokeObjectURL(url);
      }
    }

    this.documentUrls.clear();
    this.messageDocuments.clear();
  }

  // ==========================================================
  // CONVERSATION HISTORY
  // ==========================================================

  private buildHistory(): ChatHistoryMessage[] {

    return this.messages()
      .filter(message =>
        message.role === 'user' ||
        message.responseType !== undefined
      )
      .slice(-this.maxHistoryMessages)
      .map(message => ({
        role: message.role,
        content: message.content
      }));
  }

  // ==========================================================
  // SEND MESSAGE
  // ==========================================================

  sendMessage(): void {

    const text = this.userMessage.trim();

    if (!text || this.isTyping()) {
      return;
    }

    if (text.length > this.maxQuestionLength) {

      this.chatError.set(
        'Your question must not exceed 500 characters.'
      );

      return;
    }

    this.chatError.set('');

    const history = this.buildHistory();

    // Capture the exact document used for this request.
    const requestPolicy = this.selectedPolicyFile();

    this.addMessage('user', text);

    this.userMessage = '';
    this.isTyping.set(true);

    const formData = new FormData();

    formData.append('question', text);

    formData.append(
      'history',
      JSON.stringify(history)
    );

    if (requestPolicy) {

      formData.append(
        'policy_file',
        requestPolicy,
        requestPolicy.name
      );
    }

    this.http.post<ChatApiResponse>(
      this.apiUrl,
      formData
    ).subscribe({

      next: response => {

        this.isBackendAvailable.set(true);

        this.addMessage(
          'assistant',
          response.answer,
          response.sources ?? [],
          response.response_type,
          response.disclaimer,
          response.document_used
            ? requestPolicy
            : null
        );

        this.isTyping.set(false);
        this.scheduleScroll();
      },

      error: (error: HttpErrorResponse) => {

        this.isTyping.set(false);
        this.handleApiError(error);
      }
    });
  }

  // ==========================================================
  // QUICK QUESTIONS
  // ==========================================================

  askQuickQuestion(question: string): void {

    if (this.isTyping()) {
      return;
    }

    this.userMessage = question;
    this.sendMessage();
  }

  // ==========================================================
  // ADD MESSAGE
  // ==========================================================

  private addMessage(
    role: ChatRole,
    content: string,
    sources: ChatSource[] = [],
    responseType?: ResponseType,
    disclaimer?: string,
    sourceDocument: File | null = null
  ): void {

    this.messageId++;

    const message: ChatMessage = {
      id: this.messageId,
      role,
      content,
      timestamp: new Date(),
      sources,
      responseType,
      disclaimer
    };

    // Associate evidence with the correct document.
    this.associateDocumentWithMessage(
      message.id,
      sourceDocument,
      sources
    );

    this.messages.update(current => [
      ...current,
      message
    ]);

    this.scheduleScroll();
  }

  // ==========================================================
  // API ERROR HANDLING
  // ==========================================================

  private handleApiError(
    error: HttpErrorResponse
  ): void {

    let message =
      'Unable to process your question. Please try again.';

    if (error.status === 0) {

      this.isBackendAvailable.set(false);

      message =
        'I cannot connect to AI Health Guardian. ' +
        'Please check whether FastAPI is running.';

    } else if (error.status === 413) {

      message =
        'The uploaded PDF or request is too large.';

    } else if (error.status === 429) {

      message =
        'Too many requests. Please wait a moment ' +
        'before asking another question.';

    } else if (error.status === 422) {

      message =
        'The question or uploaded document ' +
        'could not be processed.';

    } else if (error.status >= 500) {

      message =
        'The chatbot backend encountered an error. ' +
        'Please try again.';

    } else if (
      typeof error.error?.detail === 'string'
    ) {

      message = error.error.detail;
    }

    this.chatError.set(message);

    this.addMessage('assistant', message);
  }

  // ==========================================================
  // SCROLLING
  // ==========================================================

  private scheduleScroll(): void {

    if (typeof window === 'undefined') {
      return;
    }

    if (this.scrollTimer !== undefined) {
      clearTimeout(this.scrollTimer);
    }

    this.scrollTimer = setTimeout(() => {
      this.scrollToBottom();
    }, 50);
  }

  private scrollToBottom(): void {

    if (typeof document === 'undefined') {
      return;
    }

    const container =
      document.getElementById('ai-chat-messages');

    if (container) {
      container.scrollTop = container.scrollHeight;
    }
  }

  // ==========================================================
  // CLEAR CHAT
  // ==========================================================

  clearChat(): void {

    if (this.isTyping()) {
      return;
    }

    // Release all historical document references.
    this.releaseAllDocumentReferences();

    this.messageId++;

    this.messages.set([
      {
        id: this.messageId,
        role: 'assistant',
        content:
          'Hello again! 👋\n\n' +
          'How can I help you today?',
        timestamp: new Date()
      }
    ]);

    this.chatError.set('');
    this.documentError.set('');

    this.scheduleScroll();
  }
}