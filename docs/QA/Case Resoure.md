
* In case document if the cleint has document  the logical rational to be able to asing the same document to case
* Form response what it is ? 
* The case dose not have a visa type selector its a hard typed as a text this effect the from response will return empty result this mean the logic is wrong
* Visa from catalog not shown in the view actult there is no fast way to get the selected or see the selected visa for a case. it shows only the type
* The payments not listing or created for the case the question is why we add payment amount at the client phase in the client creation this leads to confilict on payment process and transiction. 
* for the appointment for the case we need to asing a document for it the appointment letter and any document realted 
	* The adding must be either
		* Upload a document
		* Asing an existing document 
	* For the location it must asing by avaible based on the appointment type
	* it shoud have apoointment types 
		* Bio meterics
		* Meeting
		* empashy vist for visa
		* and ay other types
	THe question is a how to input those and what is the flow for suh data. this alos answers for other data needed like countries,address,cites..ets


In the appointment: the owner record is the case and the appointment has the client id refernce client as fk this field is not filed by this relation so it proucr error integraty constraint vilaotion and beeing null.

i solved it by getting the case record and ge the client for the case 
and adding ahidding input fror the client id and set its defau;lt for the cleint id 
```php
        $client = $this->getOwnerRecord()->client?->id;
```

Ok for the form response , it has no active status 
```php
   return QuestionBank::where('visa_id', $case->visa_id)

                                ->where('is_active', true)

                                ->pluck('name', 'id');
```

we query the question bank where is active and this condition will fall sincce the question bank has no is_active column.

i solve it by adding the coulmn and add a section header action to activate the question bank but now i has no action for deactivate the qeustion bank.

Deactivating the question bank dose not remove the showing of it in  a selected case. so the flow i like the following: 
A question bank sty accoicated with a case even if its deactivated but prevent it from showing up in the selectable form response options. 
I do not understand the consqunce it produce i have he fileing its not right. 


There is no question filling page it return 404 it sems the functionlty for filling is not implemented. 